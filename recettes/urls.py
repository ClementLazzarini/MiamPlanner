from django.urls import path

from . import views

urlpatterns = [
    # Recettes (CRUD)
    path('', views.RecetteListView.as_view(), name='recette_list'),
    path('recette/<int:pk>/', views.RecetteDetailView.as_view(), name='recette_detail'),
    path('recette/creer/', views.RecetteCreateView.as_view(), name='recette_creer'),
    path('recette/<int:pk>/modifier/', views.RecetteUpdateView.as_view(), name='recette_modifier'),
    path('recette/<int:pk>/supprimer/', views.RecetteDeleteView.as_view(), name='recette_supprimer'),

    # Générateur et menu de la semaine
    path('generateur/', views.GenerateurMenuView.as_view(), name='generateur'),
    path('mon-menu/', views.MonMenuView.as_view(), name='mon_menu'),
    path('mon-menu/effacer/', views.MenuEffacerView.as_view(), name='menu_effacer'),
    path('mon-menu/repas/<int:pk>/', views.RepasModifierView.as_view(), name='repas_modifier'),
    path('mon-menu/courses/', views.ListeCoursesView.as_view(), name='liste_courses'),
]
