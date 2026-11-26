import logging
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import mixins, viewsets, status, serializers
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiExample, inline_serializer
from .models import Libro,Perfil,Prestamo,Solicitud
from .serializers import LibroSerializer,PrestamoSerializer,PerfilPublicoSerializer,PerfilPrivadoSerializer,PerfilAdminSerializer,SolicitudSerializer
from .permissions import LibroPermission, IsOwnerOrReadOnly, PuedeCrearPrestamo, DocentePermission, es_admin, es_bibliotecario
from .filters import LibroFilter,LibroOrderingFilter
from .throttles import LoggedAnonThrottle,LoggedUserThrottle,BurstRateThrottle
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter
log=logging.getLogger('biblioteca.audit')
User=get_user_model()

def audit(request,evento,obj):
    log.info('actor=%s evento=%s recurso=%s id=%s',request.user.pk,evento,type(obj).__name__,obj.pk)
class AuditedMixin:
    def perform_create(self,serializer):
        obj=serializer.save(); audit(self.request,'crear',obj)
    def perform_update(self,serializer):
        obj=serializer.save(); audit(self.request,'actualizar',obj)
    def perform_destroy(self,instance):
        pk=instance.pk; name=type(instance).__name__
        try: instance.delete()
        except ProtectedError: raise ValidationError('No puede eliminarse: existen registros relacionados.')
        log.info('actor=%s evento=eliminar recurso=%s id=%s',self.request.user.pk,name,pk)

libro_ejemplo={'isbn':'9780000000001','titulo':'Algoritmos','autor':{'nombre':'Autor de ejemplo','nacionalidad':'Peruana','biografia':'Docente universitario.'},'editorial':'Editorial universitaria','anio':2023,'categoria':'ingenieria','stock':3,'ubicacion':'Piso 1 / E1'}
@extend_schema_view(create=extend_schema(examples=[OpenApiExample('Nuevo libro',value=libro_ejemplo,request_only=True)]),retrieve=extend_schema(examples=[OpenApiExample('Detalle libro',value={'id':1,'url':'http://localhost:8000/api/libros/1/',**libro_ejemplo,'disponible':True},response_only=True)]))
class LibroViewSet(AuditedMixin,viewsets.ModelViewSet):
    queryset=Libro.objects.select_related('autor').all()
    serializer_class=LibroSerializer
    permission_classes=[LibroPermission]
    filter_backends=[DjangoFilterBackend,SearchFilter,LibroOrderingFilter]
    filterset_class=LibroFilter
    search_fields=['titulo','autor__nombre']
    ordering_fields=['anio','titulo','stock']
    ordering=['id']

@extend_schema_view(create=extend_schema(examples=[OpenApiExample('Registrar préstamo',value={'usuario':3,'libro':1,'fecha_devolucion':'2026-12-10'},request_only=True)]))
class PrestamoViewSet(AuditedMixin,viewsets.ModelViewSet):
    queryset=Prestamo.objects.select_related('usuario','libro')
    serializer_class=PrestamoSerializer
    pagination_class=LimitOffsetPagination
    filter_backends=[]
    def get_permissions(self):
        if self.action=='create': return [IsAuthenticated(),PuedeCrearPrestamo()]
        if self.action in ('destroy','update','partial_update'): return [IsAdminUser()] if self.action=='destroy' else [IsAuthenticated()]
        if self.action=='devolver': return [IsAuthenticated()]
        return [IsAuthenticated(),IsOwnerOrReadOnly()]
    def get_queryset(self):
        qs=super().get_queryset(); user=self.request.user
        if not user.is_authenticated: return qs.none()
        if es_admin(user) or (self.action in ('devolver','update','partial_update') and es_bibliotecario(user)): return qs
        return qs.filter(usuario=user)
    def perform_update(self,serializer):
        if not es_bibliotecario(self.request.user): raise PermissionDenied()
        super().perform_update(serializer)
    @transaction.atomic
    def perform_destroy(self,instance):
        prestamo=Prestamo.objects.select_for_update().get(pk=instance.pk)
        if not prestamo.fecha_entrega:
            libro=Libro.objects.select_for_update().get(pk=prestamo.libro_id)
            libro.stock+=1; libro.save(update_fields=['stock'])
        super().perform_destroy(prestamo)
    @extend_schema(request=None,responses=PrestamoSerializer)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def devolver(self,request,pk=None):
        if not es_bibliotecario(request.user): raise PermissionDenied()
        obj=self.get_object(); obj=Prestamo.objects.select_for_update().get(pk=obj.pk)
        if obj.fecha_entrega: raise ValidationError('El préstamo ya fue devuelto.')
        libro=Libro.objects.select_for_update().get(pk=obj.libro_id)
        obj.fecha_entrega=timezone.localdate(); obj.save(update_fields=['fecha_entrega'])
        libro.stock+=1; libro.save(update_fields=['stock']); audit(request,'devolver',obj)
        return Response(self.get_serializer(obj).data)
    @extend_schema(responses=PrestamoSerializer(many=True))
    @action(detail=False,methods=['get'])
    def vencidos(self,request):
        qs=self.get_queryset().filter(fecha_entrega__isnull=True,fecha_devolucion__lt=timezone.localdate())
        page=self.paginate_queryset(qs)
        return self.get_paginated_response(self.get_serializer(page,many=True).data) if page is not None else Response(self.get_serializer(qs,many=True).data)

@extend_schema_view(
    list=extend_schema(
        responses=PerfilPublicoSerializer(many=True),
        examples=[OpenApiExample('Usuario público',value={'nombre':'Ana Demo','tipo':'estudiante','carrera':'Ingeniería de Sistemas'},response_only=True)],
    ),
    create=extend_schema(
        request=PerfilAdminSerializer,
        responses=PerfilPrivadoSerializer,
        examples=[OpenApiExample('Crear usuario',value={'username':'usuario_nuevo','first_name':'Ana','last_name':'Demo','email':'ana@example.org','password':'CambiarClave123!','tipo':'estudiante','carrera':'Ingeniería de Sistemas','telefono':'900000000'},request_only=True)],
    ),
    retrieve=extend_schema(
        responses=PerfilPrivadoSerializer,
        examples=[OpenApiExample('Perfil privado',value={'id':3,'nombre':'Ana Demo','tipo':'estudiante','carrera':'Ingeniería de Sistemas','email':'ana@example.org','telefono':'900000000','historial':[],'prestamos_activos':0},response_only=True)],
    ),
)
class UsuarioViewSet(AuditedMixin,viewsets.ModelViewSet):
    queryset=Perfil.objects.select_related('usuario').prefetch_related('usuario__prestamos')
    serializer_class=PerfilPrivadoSerializer
    filter_backends=[]
    def get_permissions(self):
        if self.action in ('list','create','update','partial_update','destroy'): return [IsAdminUser()]
        return [IsAuthenticated(),IsOwnerOrReadOnly()]
    def get_queryset(self):
        qs=super().get_queryset(); user=self.request.user
        if not user.is_authenticated: return qs.none()
        return qs if es_admin(user) else qs.filter(usuario=user)
    def get_serializer_class(self):
        if self.action in ('create','update','partial_update'): return PerfilAdminSerializer
        if self.action=='list': return PerfilPublicoSerializer
        return PerfilPrivadoSerializer
    def perform_destroy(self,instance):
        if instance.usuario.is_staff: raise ValidationError('Gestione administradores en Django admin.')
        super().perform_destroy(instance.usuario)
    @extend_schema(responses=PerfilPrivadoSerializer)
    @action(detail=False,methods=['get'])
    def perfil(self,request):
        obj,_=Perfil.objects.get_or_create(usuario=request.user,defaults={'tipo':'admin' if request.user.is_staff else 'estudiante'})
        return Response(self.get_serializer(obj).data)

@extend_schema_view(
    list=extend_schema(
        responses=SolicitudSerializer(many=True),
        examples=[OpenApiExample('Solicitud de reserva',value={'id':1,'usuario':10,'tipo':'reserva','libro':1,'detalle':'','fecha':'2026-11-26T10:00:00-05:00'},response_only=True)],
    ),
    create=extend_schema(
        request=SolicitudSerializer,
        responses=SolicitudSerializer,
        examples=[
            OpenApiExample('Reservar libro',value={'tipo':'reserva','libro':1},request_only=True),
            OpenApiExample('Solicitar adquisición',value={'tipo':'adquisicion','detalle':'Texto de bibliotecología universitaria'},request_only=True),
            OpenApiExample('Solicitud registrada',value={'id':1,'usuario':10,'tipo':'adquisicion','libro':None,'detalle':'Texto de bibliotecología universitaria','fecha':'2026-11-26T10:00:00-05:00'},response_only=True),
        ],
    ),
)
class SolicitudViewSet(AuditedMixin,mixins.CreateModelMixin,mixins.ListModelMixin,viewsets.GenericViewSet):
    queryset=Solicitud.objects.all().order_by('-id')
    serializer_class=SolicitudSerializer
    permission_classes=[IsAuthenticated,DocentePermission]
    filter_backends=[]
    def get_queryset(self):
        qs=super().get_queryset(); user=self.request.user
        if not user.is_authenticated: return qs.none()
        return qs if es_admin(user) else qs.filter(usuario=user)
    def perform_create(self,serializer):
        obj=serializer.save(usuario=self.request.user); audit(self.request,'crear',obj)

class TokenView(ObtainAuthToken):
    authentication_classes=[]
    permission_classes=[AllowAny]
    throttle_classes=[LoggedAnonThrottle,LoggedUserThrottle,BurstRateThrottle]
    @extend_schema(responses=inline_serializer('TokenResponse',fields={'token':serializers.CharField(),'expira':serializers.DateTimeField()}),examples=[OpenApiExample('Credenciales demo',value={'username':'admin_demo','password':'BibliotecaDemo2026!'},request_only=True)])
    @transaction.atomic
    def post(self,request,*args,**kwargs):
        serializer=self.serializer_class(data=request.data,context={'request':request}); serializer.is_valid(raise_exception=True)
        user=User.objects.select_for_update().get(pk=serializer.validated_data['user'].pk)
        token,_=Token.objects.get_or_create(user=user)
        if token.created+timedelta(hours=settings.TOKEN_TTL_HOURS)<=timezone.now():
            token.delete(); token=Token.objects.create(user=user)
        audit(request,'emitir_token',user)
        return Response({'token':token.key,'expira':token.created+timedelta(hours=settings.TOKEN_TTL_HOURS)})
