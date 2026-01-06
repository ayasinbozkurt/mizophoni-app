import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mizo_bdt.settings')
django.setup()

from cbt.models import CBTModule, CBTExercise


def populate_cbt():
    # Clear existing data for a clean setup
    CBTExercise.objects.all().delete()
    CBTModule.objects.all().delete()

    # Modules
    kriz = CBTModule.objects.create(
        title="Kriz Anı Yönetimi",
        description="Tetik anında sinir sistemini regüle edip kontrolü geri kazanma.",
        order=1
    )
    fark = CBTModule.objects.create(
        title="Öğrenme ve Farkındalık",
        description="Tetik–düşünce–duygu zincirini fark ederek kalıcı öğrenme.",
        order=2
    )
    uzun = CBTModule.objects.create(
        title="Uzun Vadeli İyileşme",
        description="Ses toleransını artırma ve yeni koşullama ile kalıcı iyileşme.",
        order=3
    )

    # Exercises (content kept concise; UI can render rich formatting)
    def add(module, title, works, when):
        CBTExercise.objects.create(
            module=module,
            title=title,
            content=f"Ne işe yarar: {works}\nNe zaman: {when}",
            exercise_type='text'
        )

    # 1–7: Kriz anı
    add(kriz, "Kutu Nefesi (4-4-4-4)", "Sinir sistemini hızlıca sakinleştirir, kalp atımını dengeler.", "Tetik yeni başladıysa.")
    add(kriz, "4-7-8 Nefesi", "Aşırı uyarılmayı düşürür, gevşeme sağlar.", "Öfke/gerginlik yükselmişse.")
    add(kriz, "Fizyolojik İç Çekiş", "Stresi en hızlı düşüren nefeslerden biridir.", "Ani patlama hissi geldiğinde.")
    add(kriz, "5-4-3-2-1 Topraklama", "Zihni sesten koparıp ‘şu ana’ getirir.", "Ses zihne yapıştığında.")
    add(kriz, "Progresif Kas Gevşetme (Kısa)", "Bedendeki öfke ve gerginliği boşaltır.", "Vücut kasılmışsa (çene, omuz, yumruk).")
    add(kriz, "Çene – Omuz Gevşetme", "Mizofonide en çok gerilen bölgeleri rahatlatır.", "Diş sıkma, omuz kaldırma fark edildiğinde.")
    add(kriz, "Etiketle ve Bırak (Noting)", "Duygu ile özdeşmeyi azaltır.", "‘Dayanamıyorum’ düşüncesi gelince.")

    # 8: Farkındalık
    add(fark, "Otomatik Düşünce Kaydı (BDT)", "Tetik → düşünce → duygu zincirini fark ettirir.", "Tetik geçtikten sonra.")

    # 9–10: Uzun vadeli
    add(uzun, "Kademeli Maruz Kalma", "Ses toleransını yavaş ve güvenli artırır.", "Tetik yokken, planlı çalışmalarda.")
    add(uzun, "Karşı Koşullama + Sound Blending", "Tetik sesi tehdit yerine nötr/zararsız algılatır.", "Evde, kontrollü ortamda.")

    print("CBT modules and exercises populated: 10 techniques across 3 modules.")


if __name__ == "__main__":
    populate_cbt()
