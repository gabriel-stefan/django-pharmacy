from django.contrib import admin
from .models import Category, Supplier, Tag, Product, Discount, ProductImage, Prospect, CustomUser, Promotion, ProductView, Order, OrderItem
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html

admin.site.site_header = "Panoul Administrativ Farmacie Online"
admin.site.site_title = "Farmacie Online Admin"
admin.site.index_title = "Bine ati venit în Panoul Admin al Farmaciei Online!"

class PriceFilter(admin.SimpleListFilter):
    title = 'Price'
    parameter_name = 'price'

    def lookups(self, request, model_admin):
        return [
            ('<50', 'Sub 50'),
            ('50-100', '50-100'),
            ('>100', 'Peste 100'),
        ]

    def queryset(self, request, queryset):
        if self.value() == '<50':
            return queryset.filter(price__lt=50)
        if self.value() == '50-100':
            return queryset.filter(price__gte=50, price__lte=100)
        if self.value() == '>100':
            return queryset.filter(price__gt=100)
        return queryset

class StockFilter(admin.SimpleListFilter):
    title = 'Stock'
    parameter_name = 'stock'

    def lookups(self, request, model_admin):
        return [
            ('0', 'Stoc 0'),
            ('1-50', '1-50'),
            ('51-100', '51-100'),
            ('>100', 'Peste 100'),
        ]

    def queryset(self, request, queryset):
        if self.value() == '0':
            return queryset.filter(stock=0)
        if self.value() == '1-50':
            return queryset.filter(stock__gte=1, stock__lte=50)
        if self.value() == '51-100':
            return queryset.filter(stock__gte=51, stock__lte=100)
        if self.value() == '>100':
            return queryset.filter(stock__gt=100)
        return queryset


class AvailableFilter(admin.SimpleListFilter):
    title = 'Available'
    parameter_name = 'available'

    def lookups(self, request, model_admin):
        return [
            ('yes', 'Disponibil'),
            ('no', 'Indisponibil'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.filter(available=True)
        if self.value() == 'no':
            return queryset.filter(available=False)
        return queryset


class CategoryFilter(admin.SimpleListFilter):
    title = 'Category'
    parameter_name = 'category'

    def lookups(self, request, model_admin):
        categories = set(Category.objects.all())
        return [(c.id, c.name) for c in categories]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(category__id=self.value())
        return queryset

class SupplierFilter(admin.SimpleListFilter):
    title = 'Supplier'
    parameter_name = 'supplier'

    def lookups(self, request, model_admin):
        suppliers = set(Supplier.objects.all())
        return [(s.id, s.name) for s in suppliers]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(suppliers__id=self.value())
        return queryset

class TagFilter(admin.SimpleListFilter):
    title = 'Tag'
    parameter_name = 'tag'

    def lookups(self, request, model_admin):
        tags = set(Tag.objects.all())
        return [(t.id, t.name) for t in tags]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(tags__id=self.value())
        return queryset

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    fields = ('slug', 'name', 'description')
    list_display = ('name', 'slug')
    search_fields = ('name', 'slug')  

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_email', 'phone_number')
    list_filter = ('name', )
    search_fields = ('name', 'contact_email') 

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name', 'slug')

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'stock', 'available', 'created_at', 'category')
    search_fields = ('name', 'description')
    ordering = ('-created_at',)
    list_filter = (PriceFilter, StockFilter, AvailableFilter, CategoryFilter, SupplierFilter, TagFilter)

    fieldsets = (
        ('Informatii generale despre produs', {'fields': ('name', 'description', 'price', 'stock', 'available')}),
        ('Relatii', {'fields': ('category', 'suppliers', 'tags')}),
        ('Metadate', {'fields': ('created_at',), 'classes': ('collapse',)}),
    )
    readonly_fields = ('created_at',)
    list_per_page = 10  

@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ('name', 'product', 'percentage', 'start_date', 'end_date')
    search_fields = ('name', 'product__name')  

@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'alt_text', 'image_tag')
    search_fields = ('product__name', 'alt_text') 

    def image_tag(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" />', obj.image.url)
        return "-"
    image_tag.short_description = 'Imagine'

@admin.register(Prospect)
class ProspectAdmin(admin.ModelAdmin):
    list_display = ('product',)
    search_fields = ('product__name', 'indications') 


class OrderItemInline(admin.TabularInline):  
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'price')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'created_at', 'status')
    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'user__email')
    ordering = ('-created_at',)
    inlines = [OrderItemInline]

@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'expiration_date', 'active')
    search_fields = ('name', 'subject', 'message')
    list_filter = ('active', 'categories')
    filter_horizontal = ('categories',)


@admin.register(ProductView)
class ProductViewAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'viewed_at')
    search_fields = ('user__username', 'product__name')
    list_filter = ('viewed_at',)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser

    list_display = ('username', 'email', 'first_name', 'last_name', 'email_confirmat', 'blocat', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_active', 'email_confirmat', 'blocat')
    search_fields = ('email', 'username')
    ordering = ('username',)

    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('Date personale', {'fields': ('first_name', 'last_name', 'phone_number', 'address', 'city', 'birth_date', 'gender', 'loyalty_points', 'newsletter_subscribed', 'cod', 'email_confirmat', 'blocat')}),
        ('Permisiuni', {'fields': ('is_staff', 'is_active', 'groups', 'user_permissions')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username', 'email', 'password1', 'password2',
                'first_name', 'last_name', 'phone_number', 'address', 'city',
                'birth_date', 'gender', 'loyalty_points', 'newsletter_subscribed', 'email_confirmat', 'blocat',
                'is_staff', 'is_active'
            )
        }),
    )

    def get_fieldsets(self, request, obj=None):
        if request.user.is_superuser:
            return self.fieldsets

        return (
            (None, {'fields': ('username',)}),
            ('Date personale', {'fields': ('first_name', 'last_name', 'email', 'blocat')}),
        )

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ()
        return ('username', 'password')

    def has_delete_permission(self, request, obj=None):
        if request.user.is_superuser:
            return True
        return False

    def has_add_permission(self, request):
        if request.user.is_superuser:
            return True
        return False





