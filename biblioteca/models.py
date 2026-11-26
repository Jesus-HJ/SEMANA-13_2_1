from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class Autor(models.Model):
    nombre = models.CharField(max_length=180)
    nacionalidad = models.CharField(max_length=100)
    biografia = models.TextField(blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['nombre','nacionalidad'],name='autor_unico')]
    def __str__(self): return self.nombre

class Libro(models.Model):
    isbn = models.CharField(max_length=17, unique=True)
    titulo = models.CharField(max_length=250)
    autor = models.ForeignKey(Autor,on_delete=models.PROTECT,related_name='libros')
    editorial = models.CharField(max_length=150)
    anio = models.PositiveSmallIntegerField(validators=[MinValueValidator(1),MaxValueValidator(2100)],db_index=True)
    categoria = models.CharField(max_length=100,db_index=True)
    stock = models.PositiveIntegerField(default=0)
    ubicacion = models.CharField(max_length=120)
    class Meta:
        ordering = ['id']
    def __str__(self): return self.titulo

class Perfil(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,primary_key=True,related_name='perfil')
    tipo = models.CharField(max_length=15,choices=[('estudiante','Estudiante'),('docente','Docente'),('investigador','Investigador'),('bibliotecario','Bibliotecario'),('admin','Administrador')],default='estudiante')
    carrera = models.CharField(max_length=120,blank=True)
    telefono = models.CharField(max_length=25,blank=True)
    class Meta:
        ordering = ['usuario_id']
    def __str__(self): return self.usuario.get_username()

class Prestamo(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='prestamos')
    libro = models.ForeignKey(Libro,on_delete=models.PROTECT,related_name='prestamos')
    fecha_prestamo = models.DateField(default=timezone.localdate)
    fecha_devolucion = models.DateField()
    fecha_entrega = models.DateField(null=True,blank=True)
    class Meta:
        ordering = ['-fecha_prestamo','-id']
        indexes = [models.Index(fields=['usuario','fecha_entrega'],name='prest_usuario_entrega'),models.Index(fields=['fecha_entrega','fecha_devolucion'],name='prest_entrega_venc')]
    @property
    def estado(self):
        if self.fecha_entrega: return 'devuelto'
        return 'vencido' if self.fecha_devolucion < timezone.localdate() else 'activo'
    @property
    def dias_restantes(self): return (self.fecha_devolucion-timezone.localdate()).days
    @property
    def multa(self): return max(0, ((self.fecha_entrega or timezone.localdate())-self.fecha_devolucion).days)*2
    def __str__(self): return f'{self.usuario} - {self.libro}'

class Solicitud(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='solicitudes')
    tipo = models.CharField(max_length=12,choices=[('reserva','Reserva'),('adquisicion','Adquisición')])
    libro = models.ForeignKey(Libro,on_delete=models.PROTECT,null=True,blank=True)
    detalle = models.CharField(max_length=250,blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
