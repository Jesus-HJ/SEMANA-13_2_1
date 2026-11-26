from django.contrib import admin
from django.urls import include,path
from django.views.generic import TemplateView
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView,SpectacularSwaggerView,SpectacularRedocView
from biblioteca.views import LibroViewSet,PrestamoViewSet,UsuarioViewSet,SolicitudViewSet,TokenView
router=DefaultRouter()
router.register('libros',LibroViewSet,basename='libro')
router.register('prestamos',PrestamoViewSet,basename='prestamo')
router.register('usuarios',UsuarioViewSet,basename='usuario')
router.register('solicitudes',SolicitudViewSet,basename='solicitud')
urlpatterns=[path('',TemplateView.as_view(template_name='biblioteca/catalogo.html'),name='root'),path('admin/',admin.site.urls),path('api/token/',TokenView.as_view(),name='token'),path('api/schema/',SpectacularAPIView.as_view(),name='schema'),path('api/docs/',SpectacularSwaggerView.as_view(url_name='schema'),name='swagger'),path('api/redoc/',SpectacularRedocView.as_view(url_name='schema'),name='redoc'),path('api-auth/',include('rest_framework.urls')),path('api/',include(router.urls))]
