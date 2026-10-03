"""SAHNE ARKASI — özel şablon filtreleri."""
from django import template

register = template.Library()


@register.filter
def bas_harfler(user):
    """Kullanıcı için avatar baş harflerini üretir (ör. 'Ayşe Kaya' -> 'AK')."""
    if not user:
        return '?'
    profil = getattr(user, 'profil', None)
    ad = (
        (profil.goruntulenecek_ad if profil else '')
        or user.get_full_name() or user.username
    ).strip()
    parcalar = [p for p in ad.split() if p]
    if not parcalar:
        return '?'
    if len(parcalar) == 1:
        return parcalar[0][:2].upper()
    return (parcalar[0][0] + parcalar[-1][0]).upper()


@register.filter
def rol_rozet(uyelik):
    """Üyelik rolüne göre Bootstrap rozet sınıfı döndürür."""
    rol = getattr(uyelik, 'rol', '')
    return {
        'yonetmen': 'text-bg-warning',
        'teknik': 'text-bg-secondary',
    }.get(rol, 'text-bg-info')


@register.filter
def durum_rozet(durum):
    """Yoklama durumuna göre rozet sınıfı."""
    return {
        'evet': 'text-bg-success',
        'belki': 'text-bg-warning',
        'hayir': 'text-bg-danger',
    }.get(durum, 'text-bg-secondary')
