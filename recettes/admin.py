from django.contrib import admin

from .models import Menu, Moment, Recette, Repas, Tag


@admin.register(Recette)
class RecetteAdmin(admin.ModelAdmin):
    list_display = ('nom', 'temps_preparation', 'temps_cuisson')
    list_filter = ('moments', 'tags')
    search_fields = ('nom', 'ingredients')
    filter_horizontal = ('tags', 'moments')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ('nom',)


@admin.register(Moment)
class MomentAdmin(admin.ModelAdmin):
    list_display = ('libelle', 'code', 'ordre')
    list_editable = ('ordre',)


class RepasInline(admin.TabularInline):
    model = Repas
    extra = 0
    autocomplete_fields = ('recette',)


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'cree_le')
    inlines = [RepasInline]
