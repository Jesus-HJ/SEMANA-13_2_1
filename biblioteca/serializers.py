from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field
from .models import Autor,Libro,Perfil,Prestamo,Solicitud
User=get_user_model()

class AutorSerializer(serializers.ModelSerializer):
    class Meta:
        model=Autor
        fields=['nombre','nacionalidad','biografia']

class LibroSerializer(serializers.ModelSerializer):
    url=serializers.HyperlinkedIdentityField(view_name='libro-detail')
    autor=AutorSerializer()
    disponible=serializers.SerializerMethodField()
    class Meta:
        model=Libro
        fields=['id','url','isbn','titulo','autor','editorial','anio','categoria','stock','ubicacion','disponible']
    def get_disponible(self,obj)->bool: return obj.stock>0
    def _autor(self,data):
        autor,_=Autor.objects.get_or_create(nombre=data['nombre'],nacionalidad=data['nacionalidad'],defaults={'biografia':data.get('biografia','')})
        if 'biografia' in data and autor.biografia!=data['biografia']:
            autor.biografia=data['biografia']; autor.save(update_fields=['biografia'])
        return autor
    @transaction.atomic
    def create(self,validated_data):
        validated_data['autor']=self._autor(validated_data['autor'])
        return super().create(validated_data)
    @transaction.atomic
    def update(self,instance,validated_data):
        instance=Libro.objects.select_for_update().get(pk=instance.pk)
        if 'autor' in validated_data:
            current={'nombre':instance.autor.nombre,'nacionalidad':instance.autor.nacionalidad,'biografia':instance.autor.biografia}
            current.update(validated_data.pop('autor')); validated_data['autor']=self._autor(current)
        return super().update(instance,validated_data)

class PrestamoSerializer(serializers.ModelSerializer):
    estado=serializers.CharField(read_only=True)
    dias_restantes=serializers.IntegerField(read_only=True)
    multa=serializers.DecimalField(max_digits=12,decimal_places=2,read_only=True)
    class Meta:
        model=Prestamo
        fields=['id','usuario','libro','fecha_prestamo','fecha_devolucion','fecha_entrega','estado','dias_restantes','multa']
        read_only_fields=['fecha_prestamo','fecha_entrega']
    def validate(self,attrs):
        if self.instance:
            if self.instance.fecha_entrega: raise serializers.ValidationError('Préstamo ya devuelto.')
            if any(k in attrs and attrs[k].pk!=getattr(self.instance,k+'_id') for k in ('usuario','libro')): raise serializers.ValidationError('No se permite cambiar usuario ni libro.')
            inicio=self.instance.fecha_prestamo
        else:
            inicio=timezone.localdate()
            if not attrs['usuario'].is_active: raise serializers.ValidationError({'usuario':'Usuario inactivo.'})
            if Prestamo.objects.filter(usuario=attrs['usuario'],fecha_entrega__isnull=True).count()>=5: raise serializers.ValidationError({'usuario':'Máximo cinco préstamos sin devolver.'})
            if attrs['libro'].stock<=0: raise serializers.ValidationError({'libro':'Sin stock.'})
        if attrs.get('fecha_devolucion',getattr(self.instance,'fecha_devolucion',None))<inicio: raise serializers.ValidationError({'fecha_devolucion':'No puede preceder al préstamo.'})
        return attrs
    @transaction.atomic
    def create(self,validated_data):
        usuario=User.objects.select_for_update().get(pk=validated_data['usuario'].pk)
        libro=Libro.objects.select_for_update().get(pk=validated_data['libro'].pk)
        if not usuario.is_active or Prestamo.objects.filter(usuario=usuario,fecha_entrega__isnull=True).count()>=5: raise serializers.ValidationError({'usuario':'Usuario inactivo o límite alcanzado.'})
        if libro.stock<=0: raise serializers.ValidationError({'libro':'Sin stock.'})
        libro.stock-=1; libro.save(update_fields=['stock'])
        return super().create(validated_data)
    @transaction.atomic
    def update(self,instance,validated_data):
        instance=Prestamo.objects.select_for_update().get(pk=instance.pk)
        if instance.fecha_entrega: raise serializers.ValidationError('Préstamo ya devuelto.')
        return super().update(instance,validated_data)

class PerfilPublicoSerializer(serializers.ModelSerializer):
    nombre=serializers.CharField(source='usuario.get_full_name',read_only=True)
    class Meta:
        model=Perfil
        fields=['nombre','tipo','carrera']
class PerfilPrivadoSerializer(PerfilPublicoSerializer):
    email=serializers.EmailField(source='usuario.email',read_only=True)
    historial=PrestamoSerializer(source='usuario.prestamos',many=True,read_only=True)
    prestamos_activos=serializers.SerializerMethodField()
    id=serializers.IntegerField(source='usuario_id',read_only=True)
    class Meta(PerfilPublicoSerializer.Meta): fields=['id','nombre','tipo','carrera','email','telefono','historial','prestamos_activos']
    def get_prestamos_activos(self,obj)->int:
        return sum(p.fecha_entrega is None for p in obj.usuario.prestamos.all())
class PerfilAdminSerializer(PerfilPrivadoSerializer):
    username=serializers.CharField(source='usuario.username',required=False)
    email=serializers.EmailField(source='usuario.email',required=False)
    first_name=serializers.CharField(source='usuario.first_name',required=False)
    last_name=serializers.CharField(source='usuario.last_name',required=False)
    password=serializers.CharField(write_only=True,required=False,validators=[validate_password])
    class Meta(PerfilPrivadoSerializer.Meta): fields=PerfilPrivadoSerializer.Meta.fields+['username','first_name','last_name','password']
    def validate(self,attrs):
        data=attrs.get('usuario',{})
        if not self.instance and (not data.get('username') or not attrs.get('password')): raise serializers.ValidationError('username y password requeridos.')
        if data.get('username') and User.objects.filter(username=data['username']).exclude(pk=getattr(self.instance,'pk',None)).exists(): raise serializers.ValidationError({'username':'Ya existe.'})
        if attrs.get('tipo')=='admin' or (self.instance and self.instance.usuario.is_staff):
            raise serializers.ValidationError('Gestione administradores desde Django admin.')
        return attrs
    def _rol(self,user,tipo):
        from django.contrib.auth.models import Group
        group,_=Group.objects.get_or_create(name='bibliotecario')
        if tipo=='bibliotecario': user.groups.add(group)
        else: user.groups.remove(group)
    @transaction.atomic
    def create(self,data):
        usuario=User.objects.create_user(password=data.pop('password'),**data.pop('usuario'))
        perfil=Perfil.objects.create(usuario=usuario,**data); self._rol(usuario,perfil.tipo); return perfil
    @transaction.atomic
    def update(self,instance,data):
        user=instance.usuario
        for k,v in data.pop('usuario',{}).items(): setattr(user,k,v)
        if 'password' in data: user.set_password(data.pop('password'))
        user.save(); perfil=super().update(instance,data); self._rol(user,perfil.tipo); return perfil

class SolicitudSerializer(serializers.ModelSerializer):
    class Meta:
        model=Solicitud
        fields=['id','usuario','tipo','libro','detalle','fecha']
        read_only_fields=['usuario','fecha']
    def validate(self,attrs):
        if attrs['tipo']=='reserva' and not attrs.get('libro'): raise serializers.ValidationError('Indique el libro.')
        if attrs['tipo']=='adquisicion' and not attrs.get('detalle'): raise serializers.ValidationError('Describa la adquisición.')
        return attrs
