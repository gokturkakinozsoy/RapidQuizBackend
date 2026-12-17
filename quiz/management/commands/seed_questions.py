from django.core.management.base import BaseCommand
from django.db import transaction

from quiz.models import Category, Question

CATEGORIES = [
    {
        "name": "Yazılım",
        "slug": "yazilim",
        "description": "Programlama dilleri, algoritmalar, web ve geliştirme süreçleri",
        "color_hex": "#3B82F6",
        "icon": "code",
    },
    {
        "name": "Yapay Zeka",
        "slug": "yapay-zeka",
        "description": "Makine öğrenmesi, derin öğrenme, LLM ve güncel YZ kavramları",
        "color_hex": "#8B5CF6",
        "icon": "brain",
    },
    {
        "name": "Bilgisayar Mühendisliği",
        "slug": "bilgisayar-muhendisligi",
        "description": "Veri yapıları, işletim sistemleri, ağlar, donanım ve mimari",
        "color_hex": "#06B6D4",
        "icon": "cpu",
    },
    {
        "name": "Ülkeler",
        "slug": "ulkeler",
        "description": "Başkentler, bayraklar, coğrafya ve genel kültür",
        "color_hex": "#10B981",
        "icon": "globe",
    },
    {
        "name": "Fizik",
        "slug": "fizik",
        "description": "Mekanik, elektrik, optik, termodinamik ve modern fizik",
        "color_hex": "#F97316",
        "icon": "atom",
    },
]

# (soru, [A, B, C, D], doğru seçenek)
QUESTIONS = {
    "yazilim": [
        (
            "Python'da bir listenin uzunluğunu veren fonksiyon hangisidir?",
            ["len()", "size()", "count()", "length()"],
            "A",
        ),
        (
            "HTML'de köprü (link) oluşturmak için hangi etiket kullanılır?",
            ["<link>", "<a>", "<href>", "<url>"],
            "B",
        ),
        (
            "HTTP 404 durum kodu neyi ifade eder?",
            ["Sunucu hatası", "Yetkisiz erişim", "Kaynak bulunamadı", "Yönlendirme"],
            "C",
        ),
        (
            "JavaScript'te değişken tanımlamak için kullanılan modern anahtar kelime hangisidir?",
            ["let", "define", "varible", "dim"],
            "A",
        ),
        (
            "İkili arama (binary search) algoritmasının zaman karmaşıklığı nedir?",
            ["O(n)", "O(log n)", "O(n log n)", "O(1)"],
            "B",
        ),
        (
            "Git'te uzak depodaki değişiklikleri alıp birleştiren komut hangisidir?",
            ["git push", "git pull", "git clone", "git commit"],
            "B",
        ),
        (
            "CSS'te metin rengini değiştiren özellik hangisidir?",
            ["font-color", "text-color", "color", "foreground"],
            "C",
        ),
        (
            "SQL'de bir tablodaki tüm sütunları seçmek için hangisi kullanılır?",
            ["SELECT ALL", "SELECT *", "GET *", "SHOW ALL"],
            "B",
        ),
        (
            "Big O gösteriminde O(1) ne anlama gelir?",
            ["Sabit zaman", "Doğrusal zaman", "Karesel zaman", "Logaritmik zaman"],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi bir veritabanı yönetim sistemi değildir?",
            ["PostgreSQL", "MySQL", "SQLite", "Nginx"],
            "D",
        ),
        (
            "Python'da sözlük (dict) veri yapısı neyi saklar?",
            [
                "Anahtar-değer çiftlerini",
                "Sadece sayıları",
                "Sıralı karakterleri",
                "Fonksiyonları",
            ],
            "A",
        ),
        (
            "HTTP metodlarından hangisi veri güncellemek için yaygın olarak kullanılır?",
            ["GET", "PUT", "DELETE", "HEAD"],
            "B",
        ),
        (
            "React'te bir bileşenin durumunu (state) yönetmek için kullanılan hook hangisidir?",
            ["useState", "useEffect", "useRef", "useMemo"],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi bir sürüm kontrol sistemidir?",
            ["Git", "Docker", "Redis", "Kafka"],
            "A",
        ),
        (
            "Web geliştirmede DOM neyin kısaltmasıdır?",
            [
                "Document Object Model",
                "Data Object Map",
                "Dynamic Order Method",
                "Digital Output Module",
            ],
            "A",
        ),
        (
            "Programlamada özyineleme (recursion) nedir?",
            [
                "Bir fonksiyonun kendini çağırması",
                "Döngünün sonsuz çalışması",
                "Değişkenin kopyalanması",
                "Hata yakalama",
            ],
            "A",
        ),
        (
            "SQL'de kayıtları filtrelemek için hangi madde kullanılır?",
            ["ORDER BY", "WHERE", "GROUP BY", "JOIN"],
            "B",
        ),
        (
            "Aşağıdakilerden hangisi bir CSS framework'üdür?",
            ["Tailwind CSS", "Django", "Flask", "NumPy"],
            "A",
        ),
        (
            "İkili sayı sisteminde 1011 onluk sistemde kaçtır?",
            ["9", "11", "13", "15"],
            "B",
        ),
        (
            "Git'te yeni bir dal oluşturup o dala geçmek için kullanılan komut hangisidir?",
            ["git branch -d", "git checkout -b", "git merge", "git status"],
            "B",
        ),
    ],
    "yapay-zeka": [
        (
            "Yapay sinir ağlarında bilgi taşıyan temel birim hangisidir?",
            ["Nöron", "Veritabanı", "Çekirdek", "Protokol"],
            "A",
        ),
        (
            "LLM neyin kısaltmasıdır?",
            [
                "Large Language Model",
                "Linear Learning Method",
                "Local Logic Machine",
                "Long Layer Model",
            ],
            "A",
        ),
        (
            "Makine öğrenmesinde etiketli veriyle eğitilen öğrenme türü hangisidir?",
            [
                "Denetimli öğrenme",
                "Denetimsiz öğrenme",
                "Pekiştirmeli öğrenme",
                "Boyut indirgeme",
            ],
            "A",
        ),
        (
            "Aşırı öğrenme (overfitting) nedir?",
            [
                "Modelin eğitim verisini ezberleyip yeni veride kötü performans göstermesi",
                "Modelin hiç öğrenememesi",
                "Eğitim verisinin eksik olması",
                "Donanımın yavaşlaması",
            ],
            "A",
        ),
        (
            "Görüntü tanımada yaygın olarak kullanılan evrişimli sinir ağı türü hangisidir?",
            ["CNN", "RNN", "SVM", "KNN"],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi bir optimizasyon algoritmasıdır?",
            ["Adam", "ReLU", "Softmax", "Dropout"],
            "A",
        ),
        (
            "Transformer mimarisinin temel mekanizması hangisidir?",
            ["Self-attention", "Evrişim", "Havuzlama", "Aktivasyon"],
            "A",
        ),
        (
            "İnce ayar (fine-tuning) ne anlama gelir?",
            [
                "Önceden eğitilmiş modelin belirli bir göreve uyarlanması",
                "Modelin sıfırdan eğitilmesi",
                "Verinin temizlenmesi",
                "Modelin silinmesi",
            ],
            "A",
        ),
        (
            "Üretken yapay zekada halüsinasyon nedir?",
            [
                "Modelin uydurma veya yanlış bilgi üretmesi",
                "Modelin çökmesi",
                "Eğitimin yavaşlaması",
                "Veri sızıntısı",
            ],
            "A",
        ),
        (
            "Dil modellerinde token nedir?",
            [
                "Modelin işlediği metin parçası",
                "Bir donanım birimi",
                "Eğitim hızı",
                "Kayıp fonksiyonu",
            ],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi bir kayıp fonksiyonudur?",
            ["Cross-entropy", "Gradient", "Backpropagation", "Learning rate"],
            "A",
        ),
        (
            "Pekiştirmeli öğrenmede ajanın amacı nedir?",
            [
                "Ödülü en üst düzeye çıkarmak",
                "Kayıp fonksiyonunu artırmak",
                "Veriyi etiketlemek",
                "Ağırlıkları sıfırlamak",
            ],
            "A",
        ),
        (
            "Prompt engineering neyle ilgilidir?",
            [
                "Modelden istenen çıktıyı iyileştirmek için girdi tasarlamakla",
                "Donanım seçimiyle",
                "Veritabanı şemasıyla",
                "Ağ güvenliğiyle",
            ],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi bir doğal dil işleme (NLP) görevi değildir?",
            [
                "Duygu analizi",
                "Makine çevirisi",
                "Görüntü sıkıştırma",
                "Adlandırılmış varlık tanıma",
            ],
            "C",
        ),
        (
            "RAG (Retrieval-Augmented Generation) ne yapar?",
            [
                "Harici bilgi kaynaklarından getirilen içerikle üretimi zenginleştirir",
                "Modeli sıkıştırır",
                "Görüntüleri etiketler",
                "Veritabanını yedekler",
            ],
            "A",
        ),
        (
            "Yapay zekada önyargı (bias) nedir?",
            [
                "Modelin belirli gruplara karşı sistematik haksız eğilimi",
                "Ağın gecikmesi",
                "Bellek kullanımı",
                "Eğitim süresi",
            ],
            "A",
        ),
        (
            "Modelin doğruluğu (accuracy) neyi ölçer?",
            [
                "Doğru tahminlerin toplam tahminlere oranını",
                "Eğitim süresini",
                "Model dosyasının boyutunu",
                "Veri sayısını",
            ],
            "A",
        ),
        (
            "Derin öğrenmede GPU'ların tercih edilmesinin temel nedeni nedir?",
            [
                "Paralel matris hesaplarını hızlandırması",
                "Daha az bellek kullanması",
                "İnternet gerektirmemesi",
                "Kod yazmayı kolaylaştırması",
            ],
            "A",
        ),
        (
            "Gömme (embedding) nedir?",
            [
                "Verinin anlamlı sayısal vektörlerle temsil edilmesi",
                "Modelin kaydedilmesi",
                "Verinin silinmesi",
                "Ağ katmanı sayısı",
            ],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi açık kaynak bir makine öğrenmesi kütüphanesidir?",
            ["TensorFlow", "Photoshop", "Excel", "Blender"],
            "A",
        ),
    ],
    "bilgisayar-muhendisligi": [
        (
            "İkili sistemde bir bit kaç farklı değer alabilir?",
            ["2", "4", "8", "1"],
            "A",
        ),
        (
            "1 byte kaç bittir?",
            ["4", "8", "16", "32"],
            "B",
        ),
        (
            "Aşağıdakilerden hangisi bir işletim sistemi değildir?",
            ["Linux", "Windows", "macOS", "MySQL"],
            "D",
        ),
        (
            "TCP'nin temel özelliği nedir?",
            [
                "Güvenilir ve bağlantı yönelimli iletim sağlaması",
                "Bağlantısız ve çok hızlı iletim sağlaması",
                "Verileri şifrelemesi",
                "Verileri sıkıştırması",
            ],
            "A",
        ),
        (
            "Yığın (stack) veri yapısı hangi prensiple çalışır?",
            ["LIFO", "FIFO", "Rastgele erişim", "Öncelik sırası"],
            "A",
        ),
        (
            "Kuyruk (queue) veri yapısı hangi prensiple çalışır?",
            ["FIFO", "LIFO", "Son giren ilk çıkar", "Rastgele erişim"],
            "A",
        ),
        (
            "Bir IPv4 adresi kaç bittir?",
            ["16", "32", "64", "128"],
            "B",
        ),
        (
            "Aşağıdakilerden hangisi bir donanım bileşeni değildir?",
            ["RAM", "CPU", "SSD", "Derleyici"],
            "D",
        ),
        (
            "DNS ne işe yarar?",
            [
                "Alan adlarını IP adreslerine çevirir",
                "Dosyaları sıkıştırır",
                "Ağ trafiğini şifreler",
                "Belleği yönetir",
            ],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi bir işletim sistemi zamanlama algoritması değildir?",
            ["Round Robin", "FCFS", "Dijkstra", "Öncelikli zamanlama"],
            "C",
        ),
        (
            "İkili arama ağacında (BST) sol alt ağaçtaki değerler için hangisi doğrudur?",
            [
                "Kök değerden küçüktür",
                "Kök değerden büyüktür",
                "Kök değere eşittir",
                "Sırasızdır",
            ],
            "A",
        ),
        (
            "ROM belleğin temel özelliği nedir?",
            [
                "Kalıcı ve genellikle salt okunur bellektir",
                "Geçici çalışma belleğidir",
                "Ekran kartı bileşenidir",
                "Ağ cihazıdır",
            ],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi bir ağ protokolü değildir?",
            ["HTTP", "FTP", "SMTP", "USB"],
            "D",
        ),
        (
            "İşletim sistemlerinde kilitlenme (deadlock) nedir?",
            [
                "Süreçlerin birbirini bekleyerek kilitlenmesi",
                "Bellek kullanımının artması",
                "Diskin bozulması",
                "Ağ bağlantısının kesilmesi",
            ],
            "A",
        ),
        (
            "1024 MB kaç GB'dır?",
            ["1", "2", "4", "10"],
            "A",
        ),
        (
            "Derleyici (compiler) ile yorumlayıcı (interpreter) arasındaki temel fark nedir?",
            [
                "Derleyici tüm kodu çalıştırmadan önce makine koduna çevirir",
                "Derleyici kodu her seferinde satır satır çalıştırır",
                "İkisi birebir aynıdır",
                "Yorumlayıcı hiçbir zaman çalışmaz",
            ],
            "A",
        ),
        (
            "IP adresleme ve yönlendirmeden sorumlu ağ katmanı hangisidir?",
            ["Ağ katmanı", "Uygulama katmanı", "Fiziksel katman", "Taşıma katmanı"],
            "A",
        ),
        (
            "İkili ağaçta yaprak düğümü nasıl tanımlanır?",
            [
                "Çocuğu olmayan düğüm",
                "İki çocuğu olan düğüm",
                "Kök düğüm",
                "Tek çocuğu olan düğüm",
            ],
            "A",
        ),
        (
            "Önbellek (cache) belleğin amacı nedir?",
            [
                "Sık kullanılan verilere hızlı erişim sağlamak",
                "Kalıcı depolama sağlamak",
                "Ekran görüntüsü almak",
                "Ağ yönlendirmesi yapmak",
            ],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi açık kaynak bir işletim sistemi çekirdeğidir?",
            ["Linux", "Windows NT", "MS-DOS", "iOS"],
            "A",
        ),
    ],
    "ulkeler": [
        (
            "Türkiye'nin başkenti hangisidir?",
            ["İstanbul", "Ankara", "İzmir", "Bursa"],
            "B",
        ),
        (
            "Japonya'nın başkenti hangisidir?",
            ["Osaka", "Tokyo", "Kyoto", "Nagoya"],
            "B",
        ),
        (
            "Fransa'nın başkenti hangisidir?",
            ["Lyon", "Marsilya", "Paris", "Nice"],
            "C",
        ),
        (
            "İtalya'nın başkenti hangisidir?",
            ["Milano", "Roma", "Venedik", "Napoli"],
            "B",
        ),
        (
            "Mısır'ın başkenti hangisidir?",
            ["İskenderiye", "Kahire", "Giza", "Luksor"],
            "B",
        ),
        (
            "Brezilya'nın başkenti hangisidir?",
            ["Rio de Janeiro", "São Paulo", "Brasília", "Salvador"],
            "C",
        ),
        (
            "Avustralya'nın başkenti hangisidir?",
            ["Sidney", "Melbourne", "Canberra", "Perth"],
            "C",
        ),
        (
            "Kanada'nın başkenti hangisidir?",
            ["Toronto", "Vancouver", "Ottawa", "Montreal"],
            "C",
        ),
        (
            "Aşağıdakilerden hangisi bağımsız bir ülke değildir?",
            ["İzlanda", "İrlanda", "İsviçre", "Grönland"],
            "D",
        ),
        (
            "2024 itibarıyla dünyanın en kalabalık ülkesi hangisidir?",
            ["Çin", "Hindistan", "ABD", "Endonezya"],
            "B",
        ),
        (
            "Dünyanın en büyük okyanusu hangisidir?",
            ["Atlantik", "Hint", "Pasifik", "Arktik"],
            "C",
        ),
        (
            "Aşağıdaki ülkelerden hangisinin toprakları hem Avrupa hem Asya'dadır?",
            ["Türkiye", "Yunanistan", "İtalya", "İspanya"],
            "A",
        ),
        (
            "Bayrağı kırmızı zemin üzerine beyaz bir haçtan oluşan ülke hangisidir?",
            ["İsviçre", "İsveç", "Norveç", "Finlandiya"],
            "A",
        ),
        (
            "Amazon Nehri hangi kıtadadır?",
            ["Güney Amerika", "Afrika", "Asya", "Kuzey Amerika"],
            "A",
        ),
        (
            "Everest Dağı hangi iki ülke arasındadır?",
            ["Nepal - Çin", "Hindistan - Çin", "Nepal - Hindistan", "Butan - Çin"],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi Avrupa Birliği üyesi değildir?",
            ["Norveç", "Almanya", "Fransa", "İspanya"],
            "A",
        ),
        (
            "Kıbrıs adası hangi denizdedir?",
            ["Akdeniz", "Karadeniz", "Ege Denizi", "Kızıldeniz"],
            "A",
        ),
        (
            "Aşağıdaki ülkelerden hangisi Güney Yarımküre'de değildir?",
            ["Avustralya", "Arjantin", "Kanada", "Güney Afrika"],
            "C",
        ),
        (
            "Rusya'nın başkenti hangisidir?",
            ["St. Petersburg", "Moskova", "Kazan", "Novosibirsk"],
            "B",
        ),
        (
            "Aşağıdakilerden hangisi Afrika kıtasında bulunan bir ülkedir?",
            ["Kenya", "Şili", "Peru", "Tayland"],
            "A",
        ),
    ],
    "fizik": [
        (
            "SI birim sisteminde kuvvetin birimi hangisidir?",
            ["Newton", "Joule", "Watt", "Pascal"],
            "A",
        ),
        (
            "Işığın boşluktaki hızı yaklaşık olarak kaçtır?",
            ["3 × 10^5 km/s", "3 × 10^8 km/s", "3 × 10^3 km/s", "1,5 × 10^8 km/s"],
            "A",
        ),
        (
            "Newton'un ikinci hareket yasası hangisidir?",
            ["F = m · a", "E = mc²", "V = I · R", "P = F / A"],
            "A",
        ),
        (
            "Elektrik direncinin birimi hangisidir?",
            ["Ohm", "Volt", "Amper", "Farad"],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi temel kuvvetlerden biri değildir?",
            ["Kütle çekim kuvveti", "Elektromanyetik kuvvet", "Güçlü nükleer kuvvet", "Sürtünme kuvveti"],
            "D",
        ),
        (
            "Enerjinin korunumu yasası neyi ifade eder?",
            [
                "Enerji yoktan var edilemez, yok edilemez; yalnızca biçim değiştirir",
                "Kuvvet her zaman sabittir",
                "Hız daima artar",
                "Kütle her zaman yok olur",
            ],
            "A",
        ),
        (
            "Ses dalgası hangi tür dalgadır?",
            ["Boyuna dalga", "Enine dalga", "Elektromanyetik dalga", "Işık dalgası"],
            "A",
        ),
        (
            "Termodinamiğin sıfırıncı yasası neyle ilgilidir?",
            ["Termal denge", "Entropi", "Mutlak sıfır", "Basınç"],
            "A",
        ),
        (
            "Bir cismin kinetik enerjisinin formülü hangisidir?",
            ["1/2 · m · v²", "m · g · h", "m · v", "1/2 · k · x²"],
            "A",
        ),
        (
            "Görünür ışık spektrumunda en uzun dalga boyuna sahip renk hangisidir?",
            ["Kırmızı", "Mor", "Mavi", "Yeşil"],
            "A",
        ),
        (
            "Elektriksel potansiyel farkın birimi hangisidir?",
            ["Volt", "Amper", "Watt", "Coulomb"],
            "A",
        ),
        (
            "Merceklerde ışığın yön değiştirmesi hangi olaydır?",
            ["Kırılma (refraksiyon)", "Yansıma (refleksiyon)", "Girişim", "Kırınım"],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi yenilenebilir bir enerji kaynağıdır?",
            ["Güneş", "Kömür", "Doğalgaz", "Petrol"],
            "A",
        ),
        (
            "Elektromanyetik dalgalar boşlukta hangi hızla yayılır?",
            ["Işık hızıyla", "Ses hızıyla", "Sıfır hızla", "Değişken hızla"],
            "A",
        ),
        (
            "Suyun deniz seviyesindeki kaynama noktası kaçtır?",
            ["100 °C", "90 °C", "110 °C", "80 °C"],
            "A",
        ),
        (
            "Eylemsizlik kavramı hangi yasayla ilişkilidir?",
            ["Newton'un birinci yasası", "Newton'un ikinci yasası", "Newton'un üçüncü yasası", "Ohm yasası"],
            "A",
        ),
        (
            "Sesin boşlukta yayılamamasının nedeni nedir?",
            [
                "Mekanik bir dalga olup maddesel ortama ihtiyaç duyması",
                "Işıktan yavaş olması",
                "Yüksek frekansa sahip olması",
                "Enerji taşımaması",
            ],
            "A",
        ),
        (
            "100 N'luk bir kuvvet 2 m²'lik bir alana uygulanırsa basınç kaç Pascal olur?",
            ["50 Pa", "200 Pa", "100 Pa", "25 Pa"],
            "A",
        ),
        (
            "Atomun çekirdeğinde bulunan yüksüz parçacık hangisidir?",
            ["Nötron", "Proton", "Elektron", "Foton"],
            "A",
        ),
        (
            "Aşağıdakilerden hangisi vektörel bir büyüklüktür?",
            ["Hız", "Sıcaklık", "Kütle", "Zaman"],
            "A",
        ),
    ],
}


class Command(BaseCommand):
    help = "5 kategori ve her kategori için 20 soru (toplam 100) yükler."

    @transaction.atomic
    def handle(self, *args, **options):
        created_questions = 0
        updated_questions = 0

        for category_data in CATEGORIES:
            category, category_created = Category.objects.update_or_create(
                slug=category_data["slug"],
                defaults={
                    "name": category_data["name"],
                    "description": category_data["description"],
                    "color_hex": category_data["color_hex"],
                    "icon": category_data["icon"],
                    "is_active": True,
                },
            )
            action = "oluşturuldu" if category_created else "güncellendi"
            self.stdout.write(f"Kategori {action}: {category.name}")

            for text, options, correct in QUESTIONS[category_data["slug"]]:
                _, question_created = Question.objects.update_or_create(
                    category=category,
                    text=text,
                    defaults={
                        "option_a": options[0],
                        "option_b": options[1],
                        "option_c": options[2],
                        "option_d": options[3],
                        "correct_option": correct,
                    },
                )
                if question_created:
                    created_questions += 1
                else:
                    updated_questions += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Tamamlandı: {len(CATEGORIES)} kategori, "
                f"{created_questions} yeni soru, {updated_questions} güncellenen soru."
            )
        )
