"""Sinyaller: otomatik Profil oluşturma ve silinen kayıtların dosya temizliği."""
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Profil, Senaryo, SenaryoSurum


@receiver(post_save, sender=User)
def profil_olustur(sender, instance, created, raw=False, **kwargs):
    # raw: loaddata (veri taşıma) profili de yedekten yükler; burada açmak çakışma yaratır
    if created and not raw:
        Profil.objects.get_or_create(kullanici=instance)


def _dosyayi_sil_eger_kullanilmiyorsa(depolama, ad):
    """Aynı dosyaya başka bir kayıt (senaryo veya sürüm) bakmıyorsa diskten siler."""
    if not ad:
        return
    if (
        Senaryo.objects.filter(dosya=ad).exists()
        or SenaryoSurum.objects.filter(dosya=ad).exists()
    ):
        return
    depolama.delete(ad)


@receiver(post_delete, sender=Senaryo)
@receiver(post_delete, sender=SenaryoSurum)
def dosya_temizle(sender, instance, **kwargs):
    if instance.dosya:
        depolama, ad = instance.dosya.storage, instance.dosya.name
        transaction.on_commit(lambda: _dosyayi_sil_eger_kullanilmiyorsa(depolama, ad))
