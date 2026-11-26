from rest_framework.permissions import BasePermission, SAFE_METHODS, IsAdminUser
from .models import Prestamo

def es_admin(user): return bool(user.is_authenticated and user.is_staff)
def es_bibliotecario(user): return bool(user.is_authenticated and (user.is_staff or user.groups.filter(name='bibliotecario').exists()))
class LibroPermission(BasePermission):
    def has_permission(self,request,view):
        if request.method in SAFE_METHODS: return True
        if request.method=='DELETE': return IsAdminUser().has_permission(request,view)
        return es_bibliotecario(request.user)
class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self,request,view,obj):
        # En recursos privados, incluso lectura requiere ser propietario o admin.
        return es_admin(request.user) or obj.usuario_id==request.user.pk
class PuedeCrearPrestamo(BasePermission):
    message='El usuario ya tiene cinco préstamos sin devolver.'
    def has_permission(self,request,view):
        if view.action!='create': return True
        if not es_bibliotecario(request.user): return False
        usuario=request.data.get('usuario')
        try: return Prestamo.objects.filter(usuario_id=usuario,fecha_entrega__isnull=True).count()<5
        except (ValueError,TypeError): return True  # El serializer valida el ID.
class DocentePermission(BasePermission):
    def has_permission(self,request,view):
        return es_admin(request.user) or (request.user.is_authenticated and getattr(getattr(request.user,'perfil',None),'tipo',None) in ('docente','investigador'))
