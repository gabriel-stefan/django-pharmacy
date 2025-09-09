from django.urls import path
from . import views
from django.contrib.sitemaps.views import sitemap
from .sitemaps import StaticViewSitemap, ProductSitemap, CategorySitemap, PromotionSitemap

sitemaps = {
    'static': StaticViewSitemap,
    'products': ProductSitemap,
    'categories': CategorySitemap,
    'promotions': PromotionSitemap,
}

urlpatterns = [
    path('', views.home_view, name='home'),
    path('products/filter/', views.product_filter_view, name='product_filter'),
    path('contact/', views.contact_view, name='contact'),
    path('product/add/', views.add_product_view, name='add_product'),
    path('profile/', views.profile_view, name='profile'),
    path('login/', views.custom_login_view, name='login'),
    path('logout/', views.custom_logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('password_change/', views.custom_password_change_view, name='password_change'),
    path('confirma_mail/<str:cod>/', views.confirma_mail_view, name='confirma_mail'),
    path('promotii/', views.send_promotions_view, name='promotii'),
    path('oferta-click/', views.oferta_click, name='oferta_click'),
    path('oferta/', views.oferta_page, name='oferta_page'),
    path('product/<int:pk>/', views.product_detail_view, name='product_detail'),
    path('category/<int:pk>/', views.category_detail_view, name='category_detail'),
    path('promotion/<int:pk>/', views.promotion_detail_view, name='promotion_detail'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django-sitemap'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/increase/<int:item_id>/', views.increase_quantity, name='increase_quantity'),
    path('cart/decrease/<int:item_id>/', views.decrease_quantity, name='decrease_quantity'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/update/<int:item_id>/', views.update_quantity, name='update_quantity'),
    path('order/place/', views.place_order, name='place_order'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),
]

