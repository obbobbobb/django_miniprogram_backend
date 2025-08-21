from django.contrib import admin
from products.models import Product, Category, Banner

admin.site.register(Product)
admin.site.register(Category)
admin.site.register(Banner)


class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']
    list_filter = ['name']

    class Meta:
        model = Category
        fields = ['name']
        readonly_fields = ['name']
        list_display = ['name']
        search_fields = ['name']
        list_filter = ['name']

        def has_add_permission(self, request):
            return False
