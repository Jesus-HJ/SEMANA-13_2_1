from django.contrib import admin
from .models import Autor,Libro,Perfil,Prestamo,Solicitud
@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display=['isbn','titulo','categoria','stock']; search_fields=['titulo','isbn','autor__nombre']; list_filter=['categoria']
@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display=['usuario','libro','fecha_prestamo','fecha_devolucion','estado']
    # Las mutaciones de préstamo deben pasar por la API para conservar stock.
    def has_add_permission(self,request): return False
    def has_change_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return False
admin.site.register([Autor,Perfil,Solicitud])
