from django.urls import path
from .views import (
    order_v, cart_v, add_to_cart, remove_from_cart, 
    checkout_v, clear_cart, order_detail_json_v, check_orders_status_v,
    toggle_star_v, mark_notification_read_v, mark_all_notifications_read_v,
    advanced_notifications_v, delete_notification_v, delete_all_notifications_v, reorder_api
)

urlpatterns = [
    path('orders/', order_v, name='order_v'),
    path('cart/', cart_v, name='cart_v'),
    path('add-to-cart/<int:product_id>/', add_to_cart, name='add_to_cart'),
    path('remove-from-cart/<int:product_id>/', remove_from_cart, name='remove_from_cart'),
    path('clear-cart/', clear_cart, name='clear_cart'),
    path('checkout/', checkout_v, name='checkout_v'),
    path('order-detail/<int:order_id>/', order_detail_json_v, name='order_detail_json'),
    path('check-orders-status/', check_orders_status_v, name='check_orders_status'),
    path('toggle-star/<int:order_id>/', toggle_star_v, name='toggle_star'),
    path('reorder/<int:order_id>/', reorder_api, name='reorder_api'),
    path('notifications/', advanced_notifications_v, name='notifications'),
    path('notifications/mark-read/<int:note_id>/', mark_notification_read_v, name='mark_notification_read'),
    path('notifications/mark-all-read/', mark_all_notifications_read_v, name='mark_all_notifications_read'),
    path('notifications/delete/<int:note_id>/', delete_notification_v, name='delete_notification'),
    path('notifications/delete-all/', delete_all_notifications_v, name='delete_all_notifications'),
]