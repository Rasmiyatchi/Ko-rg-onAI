"""Starter taxonomy (TZ 5.3): 6 pilot crops written out below + 49 more crops in catalog_more.py
(55 crops in total) with their diseases/pests and a "healthy" class per crop.

ALL content is seeded as DRAFT. The partner agronomist must review, correct and publish it (M6).
Only agrotechnical measures are seeded (no products, no doses): chemical/biological treatments are
entered by the agronomist from the state register and the product label (TZ M4, rule 10.2).
Slugs are stable ids shared with the Gemini prompt, the local model labels and ml/taxonomy.csv.
"""

CROPS = [
    dict(slug="tomato", name_uz="Pomidor", name_ru="Томат", name_en="Tomato", category="vegetable",
         description_uz="Ochiq dala va issiqxonalarda eng ko'p ekiladigan sabzavot. Namlik va haroratga sezgir; "
                        "zamburug', bakterial va virus kasalliklariga moyil."),
    dict(slug="potato", name_uz="Kartoshka", name_ru="Картофель", name_en="Potato", category="vegetable",
         description_uz="Asosiy oziq-ovqat ekinlaridan biri. Salqin va nam davrlarda fitoftoroz xavfi yuqori."),
    dict(slug="apple", name_uz="Olma", name_ru="Яблоня", name_en="Apple", category="fruit",
         description_uz="Toshkent viloyati bog'larida keng tarqalgan meva daraxti. Bahorgi yomg'irlarda parsha xavfi oshadi."),
    dict(slug="grape", name_uz="Uzum", name_ru="Виноград", name_en="Grape", category="fruit",
         description_uz="Tokchilik — viloyatning muhim tarmog'i. Oidium va mildyu eng xavfli kasalliklar."),
    dict(slug="cucumber", name_uz="Bodring", name_ru="Огурец", name_en="Cucumber", category="vegetable",
         description_uz="Asosan issiqxonada yetishtiriladi. Havo namligi yuqori bo'lganda peronosporoz tez tarqaladi."),
    dict(slug="wheat", name_uz="Bug'doy", name_ru="Пшеница", name_en="Wheat", category="grain",
         description_uz="Asosiy g'alla ekini. Zang kasalliklari hosilni keskin kamaytirishi mumkin."),
]

# measure key -> (title_uz, description_uz)
MEASURES = {
    "sanitation": ("Kasallangan qismlarni yo'qotish",
                   "Kasallangan barg, meva va o'simlik qoldiqlarini yig'ib, daladan chiqarib yo'q qiling. "
                   "Ularni kompostga solmang."),
    "rotation": ("Almashlab ekish",
                 "Shu ekinni (va bir oiladagi ekinlarni) bir joyga kamida 2–3 yil qaytarmang."),
    "drip": ("Barglarni ho'llamaslik",
             "Tomchilatib yoki egat orqali sug'oring, yomg'irlatib sug'ormang. Sug'orishni ertalab o'tkazing."),
    "airflow": ("Shamollatishni yaxshilash",
                "Siyrak eking, pastki barglarni olib tashlang, issiqxonani muntazam shamollating."),
    "resistant": ("Chidamli nav va sog'lom urug'",
                  "Kasallikka chidamli navlarni, sertifikatlangan urug' va sog'lom ko'chatni tanlang."),
    "separate_solanaceae": ("Pomidor va kartoshkani yonma-yon ekmaslik",
                            "Fitoftoroz bir ekindan ikkinchisiga o'tadi; ularni bir-biridan uzoqroq joylashtiring."),
    "remove_infected_plants": ("Kasallangan o'simlikni olib tashlash",
                               "Virus bilan kasallangan o'simlikni davolab bo'lmaydi: ildizi bilan sug'urib, yo'q qiling."),
    "whitefly_control": ("Oqqanotdan himoya",
                         "Issiqxona eshik-derazalariga hasharot to'ri torting, sariq yelimli tutqichlar osing, "
                         "begona o'tlarni yo'qoting."),
    "hygiene": ("Asbob va qo'l gigiyenasi",
                "Ish asboblarini va qo'llarni tez-tez yuving; kasallangan o'simlikdan keyin sog'lomiga tegmang."),
    "humidity_down": ("Havo namligini pasaytirish",
                      "Issiqxonada namlikni 85% dan past tuting, kechqurun sug'ormang, kondensatni kamaytiring."),
    "mite_wash": ("Kanaga qarshi agrotexnika",
                  "Begona o'tlarni yo'qoting, o'simlik atrofidagi changni kamaytiring, quruq issiq davrda "
                  "havo namligini biroz oshiring."),
    "nitrogen_balance": ("O'g'itlash muvozanati",
                         "Ortiqcha azotli o'g'itlashdan qoching; fosfor va kaliy bilan muvozanatni saqlang."),
    "volunteer_control": ("O'z-o'zidan unib chiqqan o'simliklarni yo'qotish",
                          "Daladagi o'z-o'zidan unib chiqqan bug'doy va begona o'tlar zang uchun ko'prik bo'ladi."),
    "sowing_time": ("Ekish muddatiga rioya qilish",
                    "Tavsiya etilgan muddatda va me'yorda eking; juda erta va qalin ekish kasallikni kuchaytiradi."),
    "juniper": ("Archani nazorat qilish",
                "Zang zamburug'i archada qishlaydi: bog' yaqinidagi archalardagi o'simtalarni kesib tashlang."),
    "pruning_wounds": ("To'g'ri butash",
                       "Butashni quruq havoda o'tkazing, katta kesiklarni bog' suvog'i bilan berkiting, "
                       "kasallangan yog'ochni kesib yo'q qiling."),
    "mummies": ("Mumiyolangan mevalarni yo'qotish",
                "Daraxt yoki tokda qolgan qurigan (mumiyolangan) meva va g'ujumlarni yig'ib, yo'q qiling."),
}

FUNGAL = ["sanitation", "rotation", "drip", "airflow", "resistant"]

DISEASES = [
    # ------------------------------------------------------------------ tomato
    dict(slug="tomato-healthy", crop="tomato", kind="healthy", name_uz="Sog'lom", name_ru="Здоровое растение",
         name_en="Healthy", risk="low"),
    dict(slug="tomato-early-blight", crop="tomato", name_uz="Alternarioz (quruq dog'lanish)", name_ru="Альтернариоз",
         name_en="Early blight", sci="Alternaria solani", risk="medium",
         symptoms="Avval pastki barglarda nishonga o'xshash konsentrik halqali to'q qo'ng'ir dog'lar paydo bo'ladi, "
                  "atrofi sarg'ayadi. Dog'lar kattalashib, barg quriydi. Poya va mevada botiq qora dog'lar bo'lishi mumkin.",
         causes="Alternaria solani zamburug'i. O'simlik qoldiqlari va urug'da saqlanadi. Issiq havo (24–29°C) va "
                "namlik bilan quruqlikning almashinishi, barglarning uzoq ho'l turishi rivojlanishini tezlashtiradi.",
         season="Iyun–avgust, ayniqsa yomg'ir yoki yomg'irlatib sug'orishdan keyin.",
         similar=["tomato-target-spot", "tomato-septoria-leaf-spot", "tomato-late-blight"], measures=FUNGAL),
    dict(slug="tomato-late-blight", crop="tomato", name_uz="Fitoftoroz", name_ru="Фитофтороз", name_en="Late blight",
         sci="Phytophthora infestans", risk="high",
         symptoms="Barg chetlari va uchlarida suvli, tez kattalashadigan qo'ng'ir-qora dog'lar; nam havoda barg ostida "
                  "oq g'ubor. Poyada qoramtir dog'lar, mevada qattiq qo'ng'ir chirish. Bir necha kunda butun o'simlikni "
                  "quritishi mumkin.",
         causes="Phytophthora infestans (oomitset). Salqin (15–22°C) va nam ob-havo, shudring va tuman qulay sharoit. "
                "Kartoshkadan pomidorga o'tishi mumkin.",
         season="Yoz oxiri – kuz boshi, salqin va nam davrlar; issiqxonada yil bo'yi.",
         similar=["tomato-early-blight", "potato-late-blight"],
         measures=["sanitation", "separate_solanaceae", "drip", "airflow", "resistant"]),
    dict(slug="tomato-septoria-leaf-spot", crop="tomato", name_uz="Septorioz (oq dog'lanish)", name_ru="Септориоз",
         name_en="Septoria leaf spot", sci="Septoria lycopersici", risk="medium",
         symptoms="Pastki barglarda ko'plab mayda (2–5 mm) yumaloq dog'lar: markazi kulrang-oq, cheti to'q qo'ng'ir, "
                  "markazida mayda qora nuqtalar. Barglar sarg'ayib to'kiladi.",
         causes="Septoria lycopersici zamburug'i. O'simlik qoldiqlarida qishlaydi, yomg'ir tomchilari bilan tarqaladi.",
         season="Yozning nam davrlari.", similar=["tomato-early-blight", "tomato-bacterial-spot"], measures=FUNGAL),
    dict(slug="tomato-leaf-mold", crop="tomato", name_uz="Kladosporioz (qo'ng'ir dog'lanish)",
         name_ru="Кладоспориоз (бурая пятнистость)", name_en="Leaf mold", sci="Passalora fulva (Cladosporium fulvum)",
         risk="medium",
         symptoms="Barg ustida chegarasi noaniq och-sariq dog'lar, barg ostida esa zaytun-qo'ng'ir baxmalsimon g'ubor. "
                  "Barglar buralib quriydi. Ko'pincha issiqxonada uchraydi.",
         causes="Passalora fulva zamburug'i. Havo namligi 85% dan yuqori va shamollatish yomon bo'lganda tez rivojlanadi.",
         season="Issiqxonada bahor va kuz.", similar=["tomato-late-blight"],
         measures=["humidity_down", "airflow", "sanitation", "resistant"]),
    dict(slug="tomato-bacterial-spot", crop="tomato", name_uz="Bakterial dog'lanish", name_ru="Бактериальная пятнистость",
         name_en="Bacterial spot", sci="Xanthomonas spp.", risk="medium",
         symptoms="Barglarda mayda (1–3 mm) avval suvli, keyin qoramtir burchakli dog'lar, ba'zan sariq hoshiyali. "
                  "Mevada bo'rtib chiqqan qo'tirsimon dog'lar.",
         causes="Xanthomonas bakteriyalari. Urug' va ko'chat orqali keladi, yomg'ir va yomg'irlatib sug'orishda tarqaladi. "
                "Issiq va nam havo qulay.",
         season="Issiq va yomg'irli davrlar.", similar=["tomato-septoria-leaf-spot"],
         measures=["resistant", "drip", "hygiene", "rotation", "sanitation"]),
    dict(slug="tomato-target-spot", crop="tomato", name_uz="Korinesporoz (nishonsimon dog'lanish)",
         name_ru="Коринеспороз", name_en="Target spot", sci="Corynespora cassiicola", risk="medium",
         symptoms="Barglarda konsentrik halqali qo'ng'ir dog'lar — alternariozga o'xshaydi, lekin dog' markazi ko'pincha "
                  "yorilib tushadi. Mevada botiq dog'lar.",
         causes="Corynespora cassiicola zamburug'i. Issiq va juda nam sharoit, zich ekish.",
         season="Yozning issiq-nam davri, issiqxonalar.", similar=["tomato-early-blight"], measures=FUNGAL),
    dict(slug="tomato-yellow-leaf-curl-virus", crop="tomato", kind="virus",
         name_uz="Barg sariq jingalaklanish virusi (TYLCV)", name_ru="Вирус желтой курчавости листьев томата",
         name_en="Tomato yellow leaf curl virus", sci="Begomovirus (TYLCV)", risk="high",
         symptoms="Yosh barglar mayda bo'lib qoladi, chetlari sarg'ayib yuqoriga buraladi (qoshiqsimon). O'simlik o'sishdan "
                  "qoladi, gullar to'kiladi, hosil keskin kamayadi.",
         causes="Virus oqqanot (Bemisia tabaci) orqali tarqaladi. Kasallangan ko'chat ham manba bo'ladi.",
         season="Oqqanot ko'paygan issiq davr, issiqxonalar.", similar=["tomato-mosaic-virus"],
         measures=["remove_infected_plants", "whitefly_control", "resistant"]),
    dict(slug="tomato-mosaic-virus", crop="tomato", kind="virus", name_uz="Mozaika virusi", name_ru="Вирус мозаики томата",
         name_en="Tomato mosaic virus", sci="Tobamovirus (ToMV)", risk="medium",
         symptoms="Barglarda och va to'q yashil mozaik naqsh; barglar burishadi va shakli o'zgaradi; mevalar notekis pishadi.",
         causes="Juda chidamli virus. Qo'l, asbob-uskuna, urug' va o'simlik qoldiqlari orqali mexanik yo'l bilan yuqadi.",
         season="Butun mavsum.", similar=["tomato-yellow-leaf-curl-virus"],
         measures=["remove_infected_plants", "hygiene", "resistant"]),
    dict(slug="tomato-spider-mite", crop="tomato", kind="pest", name_uz="O'rgimchakkana", name_ru="Паутинный клещ",
         name_en="Two-spotted spider mite", sci="Tetranychus urticae", risk="medium",
         symptoms="Barg ustida mayda och nuqtalar (so'rilgan joylar), keyin barg bronza-sarg'ish tusga kirib quriydi. "
                  "Barg ostida mayda kanalar va nozik o'rgimchak to'ri.",
         causes="Tetranychus urticae kanasi. Issiq va quruq havo, changli o'simliklar.",
         season="Iyun–avgust; issiqxonada yil bo'yi.", similar=[], measures=["mite_wash", "sanitation"]),
    # ------------------------------------------------------------------ potato
    dict(slug="potato-healthy", crop="potato", kind="healthy", name_uz="Sog'lom", name_ru="Здоровое растение",
         name_en="Healthy", risk="low"),
    dict(slug="potato-early-blight", crop="potato", name_uz="Alternarioz", name_ru="Альтернариоз", name_en="Early blight",
         sci="Alternaria solani", risk="medium",
         symptoms="Pastki barglarda konsentrik halqali to'q qo'ng'ir, ko'pincha burchakli dog'lar, atrofi sarg'aygan. "
                  "Tuganaklarda botiq quruq dog'lar.",
         causes="Alternaria solani zamburug'i. Issiq havo, o'simlik zaiflashganda (masalan, azot yetishmasa) kuchayadi.",
         season="Yozning ikkinchi yarmi.", similar=["potato-late-blight"], measures=FUNGAL + ["nitrogen_balance"]),
    dict(slug="potato-late-blight", crop="potato", name_uz="Fitoftoroz", name_ru="Фитофтороз", name_en="Late blight",
         sci="Phytophthora infestans", risk="high",
         symptoms="Barglarda suvli qo'ng'ir dog'lar, nam havoda barg ostida oq g'ubor; poyalar qorayadi. Tuganaklarda "
                  "qattiq qo'ng'ir-binafsha chirish.",
         causes="Phytophthora infestans. Salqin nam havo, kasallangan urug'lik tuganak.",
         season="Salqin va nam davrlar (bahor oxiri, yoz oxiri).", similar=["potato-early-blight", "tomato-late-blight"],
         measures=["sanitation", "separate_solanaceae", "resistant", "rotation"]),
    # ------------------------------------------------------------------ apple
    dict(slug="apple-healthy", crop="apple", kind="healthy", name_uz="Sog'lom", name_ru="Здоровое растение",
         name_en="Healthy", risk="low"),
    dict(slug="apple-scab", crop="apple", name_uz="Parsha", name_ru="Парша яблони", name_en="Apple scab",
         sci="Venturia inaequalis", risk="high",
         symptoms="Barglarda zaytun-yashil, keyin qoramtir baxmalsimon dog'lar; mevada qora qo'tirsimon dog'lar va "
                  "yoriqlar. Kuchli zararlanishda barglar to'kiladi.",
         causes="Venturia inaequalis zamburug'i. To'kilgan barglarda qishlaydi va bahorgi yomg'irlarda yuqadi.",
         season="Bahor (gullash atrofida) va yomg'irli yoz.", similar=["apple-black-rot"],
         measures=["sanitation", "airflow", "resistant"]),
    dict(slug="apple-black-rot", crop="apple", name_uz="Qora chirish (qora rak)", name_ru="Черная гниль (черный рак)",
         name_en="Black rot", sci="Botryosphaeria obtusa", risk="medium",
         symptoms="Barglarda binafsha hoshiyali qo'ng'ir dog'lar (\"qurbaqa ko'zi\"); mevada konsentrik halqali qora "
                  "chirish, meva mumiyolanadi; shoxlarda rak yaralari.",
         causes="Botryosphaeria obtusa zamburug'i. Kasallangan shoxlar va mumiyolangan mevalarda saqlanadi; issiq nam havo "
                "va jarohatlar orqali kiradi.",
         season="Yoz, issiq va yomg'irli davr.", similar=["apple-scab"],
         measures=["mummies", "pruning_wounds", "sanitation"]),
    dict(slug="apple-rust", crop="apple", name_uz="Zang kasalligi", name_ru="Ржавчина яблони", name_en="Cedar apple rust",
         sci="Gymnosporangium spp.", risk="low",
         symptoms="Barg ustida och-sariq, keyin to'q sariq-zarg'aldoq dog'lar; barg ostida so'rg'ichsimon o'simtalar.",
         causes="Gymnosporangium zamburug'lari. Rivojlanishi uchun archa oraliq xo'jayin bo'ladi; bahorgi yomg'irlar qulay.",
         season="Bahor oxiri – yoz boshi.", similar=[], measures=["juniper", "resistant"]),
    # ------------------------------------------------------------------ grape
    dict(slug="grape-healthy", crop="grape", kind="healthy", name_uz="Sog'lom", name_ru="Здоровое растение",
         name_en="Healthy", risk="low"),
    dict(slug="grape-powdery-mildew", crop="grape", name_uz="Oidium (un-shudring)", name_ru="Оидиум",
         name_en="Powdery mildew", sci="Erysiphe necator", risk="high",
         symptoms="Barg, novda va g'ujumlarda kulrang-oq unsimon g'ubor; g'ujumlar yorilib, urug'i ko'rinib qoladi; "
                  "chirigan baliqqa o'xshash hid.",
         causes="Erysiphe necator zamburug'i. Issiq (20–27°C) havo, yuqori nisbiy namlik, zich va yaxshi shamollatilmagan tok.",
         season="May–avgust.", similar=["grape-downy-mildew"], measures=["airflow", "sanitation", "nitrogen_balance"]),
    dict(slug="grape-downy-mildew", crop="grape", name_uz="Mildyu (soxta un-shudring)", name_ru="Милдью",
         name_en="Downy mildew", sci="Plasmopara viticola", risk="high",
         symptoms="Barg ustida moysimon sarg'ish dog'lar, barg ostida oq paxtasimon g'ubor; g'ujumlar qo'ng'irlashib quriydi.",
         causes="Plasmopara viticola (oomitset). Yomg'ir va 10°C dan yuqori harorat, barglarning uzoq ho'l turishi.",
         season="Bahor va yozning yomg'irli davrlari.", similar=["grape-powdery-mildew"],
         measures=["airflow", "sanitation", "drip"]),
    dict(slug="grape-black-rot", crop="grape", name_uz="Qora chirish", name_ru="Черная гниль винограда",
         name_en="Black rot", sci="Guignardia bidwellii", risk="medium",
         symptoms="Barglarda qora hoshiyali qo'ng'ir dog'lar, ichida mayda qora nuqtalar; g'ujumlar qorayib burishadi "
                  "(mumiyolanadi).",
         causes="Guignardia bidwellii zamburug'i. Mumiyolangan g'ujumlarda qishlaydi; iliq yomg'irli havo qulay.",
         season="Bahor oxiri – yoz o'rtasi.", similar=["grape-leaf-blight"], measures=["mummies", "sanitation", "airflow"]),
    dict(slug="grape-esca", crop="grape", name_uz="Eska (qora qizamiq)", name_ru="Эска", name_en="Esca (black measles)",
         sci="Phaeomoniella chlamydospora, Phaeoacremonium spp.", risk="medium",
         symptoms="Barglarda tomirlar orasida \"yo'lbars chiziqlari\"ga o'xshash sarg'ish-qo'ng'ir kuyishlar; g'ujumlarda "
                  "mayda qora nuqtalar; ba'zan tup to'satdan quriydi.",
         causes="Yog'ochni zararlaydigan zamburug'lar majmuasi. Butash jarohatlari orqali kiradi, ko'pincha qari toklarda.",
         season="Yoz o'rtasi.", similar=[], measures=["pruning_wounds", "sanitation"]),
    dict(slug="grape-leaf-blight", crop="grape", name_uz="Barg dog'lanishi (izariopsis)", name_ru="Изариопсис",
         name_en="Isariopsis leaf spot", sci="Pseudocercospora vitis", risk="low",
         symptoms="Pastki barglardan boshlab notekis to'q qo'ng'ir dog'lar paydo bo'ladi, keyin barg quriydi va to'kiladi.",
         causes="Pseudocercospora vitis zamburug'i. Issiq va nam sharoit.",
         season="Yozning ikkinchi yarmi.", similar=["grape-black-rot"], measures=["sanitation", "airflow"]),
    # ------------------------------------------------------------------ cucumber
    dict(slug="cucumber-healthy", crop="cucumber", kind="healthy", name_uz="Sog'lom", name_ru="Здоровое растение",
         name_en="Healthy", risk="low"),
    dict(slug="cucumber-downy-mildew", crop="cucumber", name_uz="Peronosporoz (soxta un-shudring)",
         name_ru="Пероноспороз", name_en="Downy mildew", sci="Pseudoperonospora cubensis", risk="high",
         symptoms="Barg ustida tomirlar bilan chegaralangan burchakli sariq dog'lar, barg ostida kulrang-binafsha g'ubor. "
                  "Barglar tez quriydi.",
         causes="Pseudoperonospora cubensis. Nam havo, shudring, kunduz va tun harorati farqi; issiqxonada kondensat.",
         season="Yozning ikkinchi yarmi; issiqxonada bahor va kuz.", similar=["cucumber-powdery-mildew"],
         measures=["humidity_down", "airflow", "drip", "sanitation"]),
    dict(slug="cucumber-powdery-mildew", crop="cucumber", name_uz="Un-shudring", name_ru="Мучнистая роса",
         name_en="Powdery mildew", sci="Podosphaera xanthii", risk="medium",
         symptoms="Barg ustida oq unsimon dog'lar, keyin butun bargni qoplaydi; barglar sarg'ayib quriydi.",
         causes="Zamburug'lar. Harorat farqlari, quruq havo bilan yuqori namlikning almashinishi, ortiqcha azot.",
         season="Yoz; issiqxonada butun mavsum.", similar=["cucumber-downy-mildew"],
         measures=["airflow", "nitrogen_balance", "sanitation", "resistant"]),
    # ------------------------------------------------------------------ wheat
    dict(slug="wheat-healthy", crop="wheat", kind="healthy", name_uz="Sog'lom", name_ru="Здоровое растение",
         name_en="Healthy", risk="low"),
    dict(slug="wheat-yellow-rust", crop="wheat", name_uz="Sariq zang", name_ru="Желтая ржавчина",
         name_en="Stripe (yellow) rust", sci="Puccinia striiformis f. sp. tritici", risk="high",
         symptoms="Barglarda tomirlar bo'ylab chiziq-chiziq joylashgan mayda limonrang-sariq yostiqchalar; kuchli "
                  "zararlanishda barglar quriydi, don puchayadi.",
         causes="Puccinia striiformis. Salqin (10–15°C) nam havo va shudring; sporalar shamol bilan uzoqqa tarqaladi.",
         season="Erta bahor – may.", similar=["wheat-leaf-rust"],
         measures=["resistant", "volunteer_control", "sowing_time"]),
    dict(slug="wheat-leaf-rust", crop="wheat", name_uz="Qo'ng'ir zang", name_ru="Бурая ржавчина",
         name_en="Leaf (brown) rust", sci="Puccinia triticina", risk="medium",
         symptoms="Barg ustida tartibsiz sochilgan mayda yumaloq to'q sariq-qo'ng'ir yostiqchalar; barmoq bilan "
                  "surtilganda qo'ng'ir chang qoladi.",
         causes="Puccinia triticina. Iliq (15–25°C) nam havo.",
         season="May–iyun.", similar=["wheat-yellow-rust"], measures=["resistant", "volunteer_control", "sowing_time"]),
    dict(slug="wheat-septoria", crop="wheat", name_uz="Septorioz (barg dog'lanishi)", name_ru="Септориоз листьев",
         name_en="Septoria tritici blotch", sci="Zymoseptoria tritici", risk="medium",
         symptoms="Barglarda cho'zinchoq sariq-qo'ng'ir dog'lar, ichida mayda qora nuqtalar; pastki barglardan "
                  "yuqoriga ko'tariladi.",
         causes="Zymoseptoria tritici. Yomg'irli salqin bahor, daladagi o'simlik qoldiqlari.",
         season="Bahor.", similar=[], measures=["rotation", "sanitation", "resistant", "sowing_time"]),
    dict(slug="wheat-powdery-mildew", crop="wheat", name_uz="Un-shudring", name_ru="Мучнистая роса",
         name_en="Powdery mildew", sci="Blumeria graminis f. sp. tritici", risk="medium",
         symptoms="Barg va poyalarda oq-kulrang paxtasimon g'ubor, keyinchalik unda mayda qora nuqtalar.",
         causes="Blumeria graminis. Zich ekish, ortiqcha azot, salqin nam havo.",
         season="Bahor.", similar=[], measures=["sowing_time", "nitrogen_balance", "resistant"]),
]


# ---------------------------------------------------------------- extended catalogue (catalog_more.py)
from app.seed.catalog_more import (  # noqa: E402
    CROPS_MORE,
    DISEASES_FOR_PILOT_CROPS,
    DISEASES_MORE,
    MEASURES_MORE,
)

MEASURES.update(MEASURES_MORE)
CROPS = CROPS + CROPS_MORE
DISEASES = DISEASES + DISEASES_FOR_PILOT_CROPS + DISEASES_MORE
