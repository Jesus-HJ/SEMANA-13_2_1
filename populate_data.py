"""Datos sintéticos de demostración. Ejecutar solo en entorno local."""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import Group,User
from django.db import transaction
from django.utils import timezone
from biblioteca.models import Autor,Libro,Perfil,Prestamo
PASSWORD='BibliotecaDemo2026!'
TEMAS={'ingenieria':['Algoritmos','Bases de datos','Redes de computadoras','Ingeniería de software','Inteligencia artificial','Sistemas operativos','Cálculo numérico','Programación web','Ciberseguridad','Arquitectura de computadores'],'ciencias':['Física general','Química orgánica','Biología celular','Estadística aplicada','Álgebra lineal','Análisis matemático','Ecología','Geología','Bioquímica','Termodinámica'],'humanidades':['Historia del Perú','Filosofía contemporánea','Literatura andina','Sociología','Antropología','Lingüística','Ética profesional','Comunicación','Historia universal','Psicología'],'economia':['Microeconomía','Macroeconomía','Contabilidad','Finanzas','Gestión pública','Marketing','Econometría','Administración','Comercio internacional','Proyectos de inversión'],'investigacion':['Metodología científica','Redacción académica','Investigación cualitativa','Investigación cuantitativa','Gestión del conocimiento','Diseño experimental','Análisis de datos','Propiedad intelectual','Bibliometría','Innovación']}
@transaction.atomic
def poblar():
    if not settings.DEBUG: raise RuntimeError('Solo en DEBUG local.')
    group,_=Group.objects.get_or_create(name='bibliotecario')
    users=[]
    for i in range(12):
        username=['admin_demo','bibliotecario_demo'][i] if i<2 else f'usuario{i-1:02d}'
        tipo='admin' if i==0 else 'bibliotecario' if i==1 else 'docente' if i in (10,11) else 'estudiante'
        user,created=User.objects.get_or_create(username=username,defaults={'first_name':['Ana','Luis','María','José','Rosa','Carlos'][i%6],'last_name':f'Demo {i+1}','email':f'{username}@example.org','is_staff':i==0,'is_superuser':i==0})
        if created: user.set_password(PASSWORD); user.save()
        Perfil.objects.get_or_create(usuario=user,defaults={'tipo':tipo,'carrera':'Ingeniería de Sistemas','telefono':f'900000{i:03d}'})
        if i==1: user.groups.add(group)
        users.append(user)
    libros=[]
    for i,(cat,titulo) in enumerate((c,t) for c,ts in TEMAS.items() for t in ts):
        autor,_=Autor.objects.get_or_create(nombre=f'Autor demo {i%12+1}',nacionalidad='Peruana',defaults={'biografia':'Perfil académico ficticio para pruebas.'})
        prefijo=f'97899999{i:04d}'
        isbn=prefijo+str((-sum(int(x)*(1 if j%2==0 else 3) for j,x in enumerate(prefijo)))%10)
        libro,_=Libro.objects.get_or_create(isbn=isbn,defaults={'titulo':titulo,'autor':autor,'editorial':'Editorial Académica Demo','anio':2015+i%12,'categoria':cat,'stock':0 if i in (48,49) else 5,'ubicacion':f'Piso {1+i//25} / E{i%10+1}'})
        libros.append(libro)
    hoy=timezone.localdate()
    for i in range(30):
        user=users[2+i%10]; libro=libros[i]
        # Un préstamo de cada libro demo; no duplicar al repetir el script.
        if Prestamo.objects.filter(usuario=user,libro=libro).exists(): continue
        modo=i%3; entrega=hoy-timedelta(days=2) if modo==2 else None
        limite=hoy+timedelta(days=7) if modo==0 else hoy-timedelta(days=5)
        if entrega is None:
            if libro.stock<=0 or Prestamo.objects.filter(usuario=user,fecha_entrega__isnull=True).count()>=5: continue
            libro.stock-=1; libro.save(update_fields=['stock'])
        Prestamo.objects.create(usuario=user,libro=libro,fecha_prestamo=hoy-timedelta(days=15),fecha_devolucion=limite,fecha_entrega=entrega)
    print(f'Libros: {Libro.objects.count()} | Usuarios: {User.objects.count()} | Préstamos: {Prestamo.objects.count()}')
if __name__=='__main__': poblar()
