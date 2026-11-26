from datetime import timedelta
from django.contrib.auth.models import User,Group
from django.core.cache import cache
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from .models import Autor,Libro,Perfil,Prestamo,Solicitud

class BibliotecaTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.admin=User.objects.create_user('admin',password='Prueba123456!',is_staff=True)
        self.biblio=User.objects.create_user('biblio',password='Prueba123456!'); self.biblio.groups.add(Group.objects.create(name='bibliotecario'))
        self.alumno=User.objects.create_user('alumno',password='Prueba123456!'); self.otro=User.objects.create_user('otro')
        for u in (self.admin,self.biblio,self.alumno,self.otro): Perfil.objects.create(usuario=u)
        self.autor=Autor.objects.create(nombre='Autor prueba',nacionalidad='Peruana')
        self.libro=Libro.objects.create(isbn='9780000000001',titulo='Algoritmos',autor=self.autor,editorial='Demo',anio=2024,categoria='ingenieria',stock=6,ubicacion='Piso 1')
        self.hoy=timezone.localdate()
    def login(self,user): self.client.force_authenticate(user=user)
    def body(self): return {'usuario':self.alumno.pk,'libro':self.libro.pk,'fecha_devolucion':str(self.hoy+timedelta(days=7))}
    def prestar(self): self.login(self.biblio); return self.client.post('/api/prestamos/',self.body(),format='json')
    def test_interfaz_catalogo_y_documentacion(self):
        r=self.client.get('/'); self.assertEqual(r.status_code,200); self.assertContains(r,'Catálogo bibliográfico')
        self.assertEqual(self.client.get('/api/docs/').status_code,200)
    def test_codigos_http_privados_y_eliminacion(self):
        self.assertEqual(self.client.get('/api/prestamos/').status_code,401)
        self.login(self.alumno); self.assertEqual(self.client.get('/api/usuarios/').status_code,403)
        self.assertEqual(self.client.get('/api/usuarios/99999/').status_code,404)
        self.login(self.admin); self.assertEqual(self.client.delete(f'/api/libros/{self.libro.pk}/').status_code,204)
    def test_catalogo_publico_nested_url(self):
        r=self.client.get('/api/libros/'); self.assertEqual(r.status_code,200); item=r.data['results'][0]; self.assertTrue(item['disponible']); self.assertEqual(item['autor']['nombre'],'Autor prueba'); self.assertIn('/api/libros/',item['url'])
    def test_filtros_orden_y_paginacion(self):
        for i in range(22): Libro.objects.create(isbn=f'test{i}',titulo=f'Libro {i}',autor=self.autor,editorial='Demo',anio=2020+i%5,categoria='ingenieria',stock=1,ubicacion='E1')
        r=self.client.get('/api/libros/',{'categoria':'ingenieria','año__gte':2020,'disponible':'true','ordering':'-año'}); self.assertEqual(r.data['count'],23); self.assertEqual(len(r.data['results']),20); self.assertIsNotNone(r.data['next']); self.assertGreaterEqual(r.data['results'][0]['anio'],r.data['results'][-1]['anio'])
        self.assertEqual(self.client.get('/api/libros/',{'search':'Algoritmos'}).data['count'],1)
    def test_roles_libros(self):
        path=f'/api/libros/{self.libro.pk}/'; self.login(self.alumno); self.assertEqual(self.client.patch(path,{'stock':1}).status_code,403)
        self.login(self.biblio); self.assertEqual(self.client.patch(path,{'stock':3}).status_code,200); self.assertEqual(self.client.delete(path).status_code,403)
        self.login(self.admin); self.assertEqual(self.client.delete(path).status_code,204)
    def test_creacion_anidada(self):
        self.login(self.biblio); r=self.client.post('/api/libros/',{'isbn':'otroisbn','titulo':'Nuevo','autor':{'nombre':'Otro autor','nacionalidad':'Peruana'},'editorial':'Demo','anio':2022,'categoria':'ciencias','stock':1,'ubicacion':'E1'},format='json'); self.assertEqual(r.status_code,201); self.assertEqual(r.data['autor']['nombre'],'Otro autor')
    def test_prestar_devolver_stock(self):
        r=self.prestar(); self.assertEqual(r.status_code,201,r.data); pk=r.data['id']; self.libro.refresh_from_db(); self.assertEqual(self.libro.stock,5)
        r=self.client.post(f'/api/prestamos/{pk}/devolver/'); self.assertEqual(r.status_code,200); self.assertEqual(r.data['estado'],'devuelto'); self.libro.refresh_from_db(); self.assertEqual(self.libro.stock,6); self.assertEqual(self.client.post(f'/api/prestamos/{pk}/devolver/').status_code,400)
    def test_sin_stock(self):
        self.libro.stock=0; self.libro.save(); self.assertEqual(self.prestar().status_code,400)
    def test_limite_cinco(self):
        for _ in range(5): self.assertEqual(self.prestar().status_code,201)
        self.assertEqual(self.prestar().status_code,403); self.libro.refresh_from_db(); self.assertEqual(self.libro.stock,1)
    def test_privacidad_prestamos(self):
        pk=self.prestar().data['id']; self.login(self.otro); self.assertEqual(self.client.get(f'/api/prestamos/{pk}/').status_code,404); self.assertEqual(self.client.get('/api/prestamos/').data['count'],0)
        self.login(self.alumno); self.assertEqual(self.client.get(f'/api/prestamos/{pk}/').status_code,200); self.assertEqual(self.client.post('/api/prestamos/',self.body()).status_code,403)
    def test_vencidos_multa(self):
        p=Prestamo.objects.create(usuario=self.alumno,libro=self.libro,fecha_prestamo=self.hoy-timedelta(days=10),fecha_devolucion=self.hoy-timedelta(days=3)); self.login(self.alumno); r=self.client.get('/api/prestamos/vencidos/'); self.assertEqual(r.data['count'],1); self.assertEqual(r.data['results'][0]['multa'],'6.00'); self.assertEqual(r.data['results'][0]['dias_restantes'],-3)
    def test_usuarios_privados(self):
        self.login(self.alumno); self.assertEqual(self.client.get('/api/usuarios/').status_code,403); self.assertEqual(self.client.get(f'/api/usuarios/{self.otro.pk}/').status_code,404); self.assertIn('email',self.client.get('/api/usuarios/perfil/').data)
        self.login(self.admin); self.assertNotIn('email',self.client.get('/api/usuarios/').data['results'][0])
    def test_solicitudes_docente_investigador(self):
        docente=User.objects.create_user('docente'); Perfil.objects.create(usuario=docente,tipo='docente')
        investigador=User.objects.create_user('investigador'); Perfil.objects.create(usuario=investigador,tipo='investigador')
        self.login(docente); r=self.client.post('/api/solicitudes/',{'tipo':'reserva','libro':self.libro.pk},format='json'); self.assertEqual(r.status_code,201)
        self.login(investigador); r=self.client.post('/api/solicitudes/',{'tipo':'adquisicion','detalle':'Atlas de prueba'},format='json'); self.assertEqual(r.status_code,201)
        estudiante=User.objects.create_user('estudiante'); Perfil.objects.create(usuario=estudiante)
        self.login(estudiante); self.assertEqual(self.client.post('/api/solicitudes/',{'tipo':'reserva','libro':self.libro.pk},format='json').status_code,403)
    def test_token_expira(self):
        r=self.client.post('/api/token/',{'username':'alumno','password':'Prueba123456!'},format='json'); self.assertEqual(r.status_code,200); key=r.data['token']; self.client.credentials(HTTP_AUTHORIZATION='Token '+key); self.assertEqual(self.client.get('/api/usuarios/perfil/').status_code,200)
        Token.objects.filter(key=key).update(created=timezone.now()-timedelta(hours=25)); self.assertEqual(self.client.get('/api/usuarios/perfil/').status_code,401)
    def test_throttle(self):
        for _ in range(20): self.assertEqual(self.client.get('/api/libros/').status_code,200)
        self.assertEqual(self.client.get('/api/libros/').status_code,429)
    def test_cors(self):
        r=self.client.options('/api/libros/',HTTP_ORIGIN='https://campus.uncp.edu.pe',HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET'); self.assertEqual(r['access-control-allow-origin'],'https://campus.uncp.edu.pe'); self.assertEqual(r['access-control-allow-credentials'],'true')
        r=self.client.get('/api/libros/',HTTP_ORIGIN='https://no-permitido.example'); self.assertNotIn('access-control-allow-origin',r)
    def test_swagger_redoc(self):
        self.assertEqual(self.client.get('/api/docs/').status_code,200); self.assertEqual(self.client.get('/api/redoc/').status_code,200)
