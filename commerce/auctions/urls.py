from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("register", views.register, name="register"),
    path("create_listing",views.create_listing , name="create_listing"),
    path("listings/<int:id>" , views.show_listing,name="show_listing"),
    path("watchlist/", views.watchlist , name="watchlist"),
    path("categories/", views.categories,name="categories"),
    path("won_listings/", views.won_listings, name="won_listings"),
    path("category/<str:title>", views.show_category_listings,name="show_category_listings")
    
]
