import django_filters
from rest_framework.filters import OrderingFilter
from .models import Libro
class LibroFilter(django_filters.FilterSet):
    categoria=django_filters.CharFilter(lookup_expr='iexact')
    anio__gte=django_filters.NumberFilter(field_name='anio',lookup_expr='gte')
    disponible=django_filters.BooleanFilter(method='filtrar_disponible')
    def filtrar_disponible(self,qs,name,value): return qs.filter(stock__gt=0) if value else qs.filter(stock=0)
    class Meta:
        model=Libro
        fields=['categoria','anio__gte','disponible']
# Conserva también los nombres exactos solicitados en la guía.
LibroFilter.base_filters['año__gte']=django_filters.NumberFilter(field_name='anio',lookup_expr='gte')
class LibroOrderingFilter(OrderingFilter):
    def get_ordering(self,request,queryset,view):
        ordering=request.query_params.get(self.ordering_param)
        if ordering:
            aliases={'año':'anio','título':'titulo','-año':'-anio','-título':'-titulo'}
            fields=[aliases.get(x.strip(),x.strip()) for x in ordering.split(',')]
            valid=self.remove_invalid_fields(queryset,fields,view,request)
            if valid: return valid
        return super().get_ordering(request,queryset,view)
