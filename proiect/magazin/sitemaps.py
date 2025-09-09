from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Product, Category, Promotion

class StaticViewSitemap(Sitemap):
    priority = 0.5
    changefreq = 'weekly'

    def items(self):
        return ['home', 'product_filter', 'contact', 'add_product', 'login', 'register', 'password_change', 'oferta_page']

    def location(self, item):
        return reverse(item)


class ProductSitemap(Sitemap):
    priority = 0.8
    changefreq = 'weekly'

    def items(self):
        return Product.objects.filter(available=True)

    def location(self, obj):
        return reverse('product_detail', args=[obj.pk])

    def lastmod(self, obj):
        return obj.created_at


class CategorySitemap(Sitemap):
    priority = 0.6
    changefreq = 'monthly'

    def items(self):
        return Category.objects.all()

    def location(self, obj):
        return reverse('category_detail', args=[obj.pk])


class PromotionSitemap(Sitemap):
    priority = 0.7
    changefreq = 'weekly'

    def items(self):
        return Promotion.objects.filter(active=True)

    def location(self, obj):
        return reverse('promotion_detail', args=[obj.pk])

    def lastmod(self, obj):
        return obj.created_at
