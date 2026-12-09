"""Extended starter encyclopedia: 49 more crops grown in Uzbekistan (55 in total with data.py) and their
most important diseases, pests, parasitic plants and physiological disorders.

Written from widely known, publicly available agronomic knowledge (plant-pathology textbooks, extension
guides). Nothing is copied verbatim and no products or doses are given. Everything is seeded as DRAFT —
the partner agronomist must review and publish it (TZ M3/M6). SEED_DEMO publishes it for local demos only.

Recurring problems (powdery mildew, aphids, wilts ...) use one reviewed template text + a crop-specific
scientific name; crop-specific problems are written out individually.
"""

from __future__ import annotations

# ---------------------------------------------------------------- additional agrotechnical measures
MEASURES_MORE = {
    "weed_control": ("Begona o'tlarni yo'qotish",
                     "Dala va uning atrofidagi begona o'tlarni muntazam yo'qoting — ular zararkunanda va "
                     "kasalliklar uchun boshpana bo'ladi."),
    "beneficial_insects": ("Foydali hasharotlarni asrash",
                           "Xonqizi, oltinko'z, trixogramma kabi foydali hasharotlarni asrang: keng ta'sirli "
                           "vositalarni keraksiz ishlatmang, dala chetida gulli o'simliklar qoldiring."),
    "inspect_regularly": ("Muntazam kuzatish",
                          "Har hafta o'simliklarni, ayniqsa barg ostini ko'zdan kechiring; muammo paydo bo'lishi "
                          "bilan agronomga murojaat qiling."),
    "proper_irrigation": ("To'g'ri sug'orish",
                          "Tuproqni haddan ortiq namlamang va qurib qolishiga ham yo'l qo'ymang; suv to'planib "
                          "qolmasligi uchun drenajni yaxshilang."),
    "healthy_seedlings": ("Sog'lom ko'chat",
                          "Ko'chatni toza tuproqda, siyrak va yaxshi shamollatiladigan joyda yetishtiring; "
                          "kasallangan ko'chatlarni darhol olib tashlang."),
    "deep_plowing": ("Kuzgi shudgor",
                     "Kuzda chuqur shudgorlang: tuproqda qishlaydigan zararkunanda va kasallik qo'zg'atuvchilar kamayadi."),
    "pruning_sanitation": ("Sanitariya butashi",
                           "Qurigan, kasallangan va zararlangan shoxlarni sog'lom qismigacha kesib, daladan chiqarib "
                           "yo'q qiling; asboblarni tozalang."),
    "collect_fallen_fruit": ("To'kilgan mevalarni yig'ish",
                             "To'kilgan va zararlangan mevalarni muntazam yig'ib yo'q qiling — ularda zararkunanda "
                             "va kasallik qishlaydi."),
    "trunk_whitewash": ("Tanani himoyalash",
                        "Kuzda va erta bahorda tana va yo'g'on shoxlarni ohak bilan oqlang; po'stloq jarohatlarini "
                        "tozalab, bog' suvog'i bilan berkiting."),
    "cut_infected_shoots": ("Kasallangan novdalarni kesish",
                            "Kasallangan novdalarni ko'rinib turgan chegaradan 20–30 sm pastdan kesib yo'q qiling; "
                            "har kesishdan keyin asbobni dezinfeksiya qiling."),
    "pheromone_monitoring": ("Feromon tutqichlar bilan kuzatish",
                             "Feromon tutqichlar osib, kapalaklar uchishini kuzating — kurash muddatini agronom shu "
                             "ma'lumot asosida belgilaydi."),
    "trapping_bands": ("Tutqich kamarlar",
                       "Tanaga gofrali qog'oz yoki qopdan tutqich kamar bog'lab, unga yig'ilgan qurtlarni muntazam "
                       "yo'q qiling."),
    "certified_seed": ("Sertifikatlangan urug'",
                       "Faqat sertifikatlangan, kasalliksiz urug'lik ishlating; urug'ni kasallangan maydondan olmang."),
    "sticky_traps": ("Yelimli tutqichlar",
                     "Sariq yoki ko'k yelimli tutqichlar osib, zararkunanda sonini kuzating va kamaytiring."),
    "hand_picking": ("Qo'lda terish",
                     "Kichik maydonlarda qo'ng'izlar, lichinkalar va tuxum to'plamlarini qo'lda terib yo'q qiling."),
    "remove_parasite": ("Parazit o'simlikni yo'qotish",
                        "Parazit o'simliklarni urug' bermasidan oldin sug'urib, daladan chiqarib yo'q qiling."),
    "harvest_timely": ("O'z vaqtida yig'ish",
                       "Hosilni o'z vaqtida va quruq havoda yig'ing; shikastlangan mahsulotni ajrating."),
    "storage_dry": ("To'g'ri saqlash",
                    "Mahsulotni yaxshilab quritib, salqin, quruq va shamollatiladigan joyda saqlang; chiriganlarini "
                    "muntazam ajrating."),
}

FUNGAL = ["sanitation", "rotation", "drip", "airflow", "resistant"]
TREE_FUNGAL = ["pruning_sanitation", "sanitation", "airflow", "resistant"]

# ---------------------------------------------------------------- templates for recurring problems
T = {
    "powdery-mildew": dict(
        kind="disease", risk="medium", name_uz="Un-shudring", name_ru="Мучнистая роса", name_en="Powdery mildew",
        symptoms="Barg ustida, keyin poya va mevalarda oq-kulrang unsimon g'ubor paydo bo'ladi, u barmoq bilan oson "
                 "artiladi. Zararlangan barglar sarg'ayadi, buraladi va muddatidan oldin quriydi; hosil va sifat pasayadi.",
        causes="Un-shudring zamburug'lari (Erysiphaceae). Issiq kunlar bilan salqin nam tunlarning almashinishi, zich "
               "ekish, yomon shamollatish va ortiqcha azotli o'g'itlash kuchaytiradi.",
        season="Yozning ikkinchi yarmi; issiqxonada butun mavsum.",
        measures=["airflow", "nitrogen_balance", "sanitation", "resistant"]),
    "downy-mildew": dict(
        kind="disease", risk="high", name_uz="Soxta un-shudring (peronosporoz)",
        name_ru="Ложная мучнистая роса (пероноспороз)", name_en="Downy mildew",
        symptoms="Barg ustida sarg'ish yoki och-yashil, ko'pincha burchakli dog'lar, barg ostida esa kulrang-binafsha "
                 "yoki oq g'ubor paydo bo'ladi. Nam havoda kasallik tez tarqaladi, barglar qo'ng'irlashib quriydi.",
        causes="Oomitsetlar (Peronosporaceae). Uzoq ho'l qolgan barglar, shudring, yomg'ir, salqin havo va zich ekish.",
        season="Bahor va kuzning salqin-nam davrlari; issiqxonada kondensat bo'lganda.",
        measures=["drip", "airflow", "humidity_down", "sanitation", "resistant"]),
    "aphids": dict(
        kind="pest", risk="medium", name_uz="Shira", name_ru="Тля", name_en="Aphids",
        symptoms="Yosh novdalar, barg osti va g'unchalarda mayda yashil, qora yoki kulrang hasharotlar to'dasi. Barglar "
                 "buraladi va sarg'ayadi, ustida yopishqoq shira va qora mog'or paydo bo'ladi; shiralar viruslarni ham "
                 "tarqatadi.",
        causes="Shira bitlari (Aphididae). Issiq havo, ortiqcha azot va begona o'tlar ko'payishiga yordam beradi; "
               "chumolilar shiralarni himoya qiladi.",
        season="Bahor va yoz boshi, yangi o'sish davrida.",
        measures=["weed_control", "beneficial_insects", "nitrogen_balance", "inspect_regularly"]),
    "spider-mite": dict(
        kind="pest", risk="medium", name_uz="O'rgimchakkana", name_ru="Паутинный клещ", name_en="Spider mite",
        sci="Tetranychus urticae",
        symptoms="Barg ustida mayda och nuqtalar (so'rilgan joylar), keyin barg bronza-sarg'ish tusga kirib quriydi. "
                 "Barg ostida mayda kanalar va nozik o'rgimchak to'ri ko'rinadi.",
        causes="O'rgimchakkanalar (Tetranychidae). Issiq, quruq havo va changli sharoitda tez ko'payadi.",
        season="Iyun–avgust; issiqxonada yil bo'yi.",
        measures=["mite_wash", "weed_control", "beneficial_insects"]),
    "fusarium-wilt": dict(
        kind="disease", risk="high", name_uz="Fuzarioz so'lish", name_ru="Фузариозное увядание", name_en="Fusarium wilt",
        sci="Fusarium oxysporum",
        symptoms="O'simlik kunduzi so'liydi, avval pastki barglar sarg'ayadi, keyin butun o'simlik quriydi. Poya kesilsa, "
                 "o'tkazuvchi to'qimalar qo'ng'ir rangda bo'ladi.",
        causes="Fusarium oxysporum shakllari; tuproqda ko'p yil saqlanadi. Bir joyga qayta ekish, issiq tuproq va ildiz "
               "jarohatlari kuchaytiradi.",
        season="Yozning issiq davri.",
        measures=["rotation", "resistant", "remove_infected_plants", "proper_irrigation"]),
    "verticillium-wilt": dict(
        kind="disease", risk="high", name_uz="Vertitsillyoz so'lish (vilt)", name_ru="Вертициллёзное увядание (вилт)",
        name_en="Verticillium wilt", sci="Verticillium dahliae",
        symptoms="Barglarda tomirlar orasida sarg'ish, keyin qo'ng'ir dog'lar paydo bo'ladi (\"mozaik\" so'lish), barglar "
                 "to'kiladi. Poya kesimida o'tkazuvchi naychalar qoramtir-qo'ng'ir.",
        causes="Verticillium dahliae zamburug'i; tuproqda mikrosklerotsiylar holida ko'p yil saqlanadi. Moyil ekinlar "
               "ketma-ket ekilganda kuchayadi.",
        season="Yozning o'rtasi.",
        measures=["rotation", "resistant", "sanitation", "deep_plowing"]),
    "root-rot": dict(
        kind="disease", risk="medium", name_uz="Ildiz chirishi", name_ru="Корневая гниль", name_en="Root rot",
        symptoms="O'simlik o'sishdan qoladi, barglar sarg'ayadi va so'liydi. Ildiz va ildiz bo'g'zi qo'ng'irlashib "
                 "chiriydi, ildizlar oson uziladi.",
        causes="Tuproq zamburug'lari (Fusarium, Rhizoctonia, Pythium va boshqalar). Ortiqcha sug'orish, zich va sovuq "
               "tuproq, almashlab ekmaslik.",
        season="Butun mavsum, ayniqsa ortiqcha namlikda.",
        measures=["proper_irrigation", "rotation", "sanitation"]),
    "damping-off": dict(
        kind="disease", risk="medium", name_uz="Ko'chat qora oyog'i", name_ru="Чёрная ножка", name_en="Damping-off",
        symptoms="Ko'chatlarning ildiz bo'g'zi qorayadi va ingichkalashadi, ko'chat yiqilib quriydi. Ko'pincha "
                 "ko'chatxonada to'p-to'p bo'lib uchraydi.",
        causes="Pythium, Rhizoctonia va boshqa tuproq zamburug'lari. Qalin ekish, ortiqcha namlik va past harorat.",
        season="Ko'chat yetishtirish davri (erta bahor).",
        measures=["proper_irrigation", "airflow", "healthy_seedlings"]),
    "rust": dict(
        kind="disease", risk="medium", name_uz="Zang", name_ru="Ржавчина", name_en="Rust",
        symptoms="Barglarda mayda zang rangli (sariq-qo'ng'ir) yostiqchalar — sporalar to'plami paydo bo'ladi; "
                 "barmoqqa \"chang\" yuqadi. Kuchli zararlanishda barglar quriydi va to'kiladi.",
        causes="Zang zamburug'lari (Pucciniales). Sporalar shamol bilan tarqaladi; nam havo va shudring qulay.",
        season="Bahor oxiri – yoz.",
        measures=["resistant", "sanitation", "airflow"]),
    "leaf-spot": dict(
        kind="disease", risk="medium", name_uz="Barg dog'lanishi", name_ru="Пятнистость листьев", name_en="Leaf spot",
        symptoms="Barglarda yumaloq yoki burchakli qo'ng'ir, kulrang yoki qoramtir dog'lar, ko'pincha hoshiyali. "
                 "Dog'lar qo'shilib, barg sarg'ayadi va quriydi.",
        causes="Dog'lanish chaqiruvchi zamburug'lar; o'simlik qoldiqlarida qishlaydi, yomg'ir tomchilari va nam havo "
               "bilan tarqaladi.",
        season="Yozning nam davrlari.",
        measures=FUNGAL),
    "gray-mold": dict(
        kind="disease", risk="medium", name_uz="Kulrang chirish", name_ru="Серая гниль", name_en="Gray mold",
        sci="Botrytis cinerea",
        symptoms="Meva, gul va barglarda qo'ng'ir yumshoq chirish, ustida kulrang momiqsimon g'ubor. Nam havoda tez "
                 "tarqaladi, mevalar yaroqsiz bo'ladi.",
        causes="Botrytis cinerea zamburug'i. Salqin nam havo, zich ekish, mevalarning yerga tegishi va jarohatlar.",
        season="Gullash va hosil pishishi davri, yomg'irli kunlar.",
        measures=["airflow", "sanitation", "humidity_down", "harvest_timely"]),
    "anthracnose": dict(
        kind="disease", risk="medium", name_uz="Antraknoz", name_ru="Антракноз", name_en="Anthracnose",
        symptoms="Barg, poya va mevalarda botiq, qo'ng'ir yoki qora dog'lar; nam havoda dog'lar markazida "
                 "pushti-to'q sariq spora yostiqchalari. Mevalar chiriydi.",
        causes="Colletotrichum turkumi zamburug'lari; urug' va o'simlik qoldiqlarida saqlanadi, yomg'ir tomchilari bilan "
               "tarqaladi.",
        season="Issiq va yomg'irli davrlar.",
        measures=FUNGAL),
    "bacterial-blight": dict(
        kind="disease", risk="medium", name_uz="Bakterioz (bakterial dog'lanish)", name_ru="Бактериоз",
        name_en="Bacterial blight",
        symptoms="Barglarda suvli, keyin qoramtir burchakli dog'lar, ba'zan sariq hoshiya bilan; poya va mevalarda ham "
                 "dog'lar va yaralar paydo bo'ladi.",
        causes="Patogen bakteriyalar (Xanthomonas, Pseudomonas). Urug' va o'simlik qoldiqlarida saqlanadi; yomg'ir, "
               "yomg'irlatib sug'orish va jarohatlar orqali tarqaladi.",
        season="Issiq va nam davrlar.",
        measures=["resistant", "drip", "hygiene", "rotation", "sanitation"]),
    "mosaic-virus": dict(
        kind="virus", risk="medium", name_uz="Mozaika virusi", name_ru="Вирус мозаики", name_en="Mosaic virus",
        symptoms="Barglarda och va to'q yashil mozaik naqsh, burishish va shakl o'zgarishi; o'simlik o'sishdan qoladi, "
                 "mevalar mayda va notekis bo'ladi.",
        causes="Mozaika viruslari; shiralar, kasallangan urug' va ko'chat, asbob-uskuna orqali tarqaladi.",
        season="Butun mavsum, shira ko'paygan davrda kuchayadi.",
        measures=["remove_infected_plants", "weed_control", "hygiene", "resistant"]),
    "monilia": dict(
        kind="disease", risk="high", name_uz="Monilioz (meva chirishi)", name_ru="Монилиоз", name_en="Brown rot (Monilinia)",
        symptoms="Gullash davrida gullar va yosh novdalar to'satdan qo'ng'irlashib quriydi (\"kuyish\"). Mevalarda "
                 "qo'ng'ir chirish, ustida doira shaklida kulrang-sarg'ish spora yostiqchalari; mevalar mumiyolanib "
                 "shoxda qoladi.",
        causes="Monilinia (Monilia) zamburug'lari; mumiyolangan mevalar va kasallangan novdalarda qishlaydi. Gullash "
               "paytidagi yomg'irli salqin havo va meva jarohatlari.",
        season="Gullash davri va meva pishishi.",
        measures=["mummies", "pruning_sanitation", "airflow", "collect_fallen_fruit"]),
    "shot-hole": dict(
        kind="disease", risk="medium", name_uz="Klyasterosporioz (teshikli dog'lanish)", name_ru="Клястероспориоз",
        name_en="Shot hole", sci="Wilsonomyces carpophilus",
        symptoms="Barglarda qizg'ish-qo'ng'ir hoshiyali mayda yumaloq dog'lar paydo bo'ladi, keyin dog'lar o'rni to'kilib, "
                 "barg \"teshikli\" bo'lib qoladi. Novda va mevalarda ham dog'lar, ba'zan yelim oqishi.",
        causes="Wilsonomyces carpophilus zamburug'i; kurtak va novdalarda qishlaydi. Bahorgi yomg'irlar.",
        season="Bahor va yozning nam davrlari.",
        measures=["pruning_sanitation", "sanitation", "airflow"]),
    "gummosis": dict(
        kind="disorder", risk="medium", name_uz="Gommoz (yelim oqishi)", name_ru="Камедетечение", name_en="Gummosis",
        symptoms="Tana va shoxlardagi yoriq va jarohatlardan sariq-qo'ng'ir yelim oqadi; zararlangan shoxlar "
                 "zaiflashadi va quriydi.",
        causes="Jarohatlar, sovuq urishi, ortiqcha sug'orish va azot oqibatida yuzaga keladi; zamburug' yoki bakterial "
               "infeksiya bilan kuchayadi.",
        season="Butun mavsum, ko'pincha bahorda.",
        measures=["pruning_wounds", "proper_irrigation", "nitrogen_balance", "trunk_whitewash"]),
    "fire-blight": dict(
        kind="disease", risk="high", name_uz="Bakterial kuyish (olov kuyishi)", name_ru="Бактериальный ожог",
        name_en="Fire blight", sci="Erwinia amylovora",
        symptoms="Gullar, barglar va yosh novdalar to'satdan qorayib, xuddi kuygandek ko'rinadi; novda uchi \"cho'pon "
                 "tayog'i\" kabi egiladi. Nam havoda kasallangan joydan bakterial suyuqlik tomchilari chiqadi.",
        causes="Erwinia amylovora bakteriyasi; gullash paytida hasharotlar, yomg'ir va asboblar orqali tarqaladi. "
               "Karantin ahamiyatiga ega kasallik.",
        season="Gullash va yosh novdalar o'sishi davri (bahor).",
        measures=["cut_infected_shoots", "hygiene", "nitrogen_balance", "resistant"]),
    "codling-moth": dict(
        kind="pest", risk="high", name_uz="Olma qurti (mevaxo'r)", name_ru="Яблонная плодожорка", name_en="Codling moth",
        sci="Cydia pomonella",
        symptoms="Mevalarda kirish teshiklari, atrofida qo'ng'ir qurt chiqindilari; ichida urug' xonasigacha yo'llar. "
                 "Zararlangan mevalar erta to'kiladi.",
        causes="Cydia pomonella kapalagi qurtlari; po'stloq yoriqlari va to'kilgan barglarda qishlaydi. Mavsumda 2–3 "
               "avlod beradi.",
        season="May–avgust (har avlod chiqishida).",
        measures=["pheromone_monitoring", "collect_fallen_fruit", "trapping_bands", "sanitation"]),
    "scale-insects": dict(
        kind="pest", risk="medium", name_uz="Qalqondorlar", name_ru="Щитовки", name_en="Scale insects",
        symptoms="Shox, tana, barg va mevalarda harakatsiz mayda qalqonchalar; o'simlik zaiflashadi, barglar sarg'ayadi, "
                 "ba'zan yopishqoq shira va qora mog'or paydo bo'ladi.",
        causes="Qalqondorlar (Diaspididae, Coccidae); ko'chat va qalamchalar bilan tarqaladi, quruq issiq sharoitda "
               "ko'payadi.",
        season="Bahor oxiri – yoz (lichinkalar chiqishi davri).",
        measures=["pruning_sanitation", "beneficial_insects", "healthy_seedlings", "inspect_regularly"]),
    "smut": dict(
        kind="disease", risk="high", name_uz="Qorakuya", name_ru="Головня", name_en="Smut",
        symptoms="Boshoq, ro'vak yoki so'tada don o'rnida qora changsimon spora massasi hosil bo'ladi; kasallangan "
               "o'simliklar hosil bermaydi.",
        causes="Qorakuya zamburug'lari (Ustilaginales); urug' va tuproq orqali yuqadi.",
        season="Boshoqlash va gullash davri.",
        measures=["certified_seed", "rotation", "sanitation", "resistant"]),
    "thrips": dict(
        kind="pest", risk="medium", name_uz="Trips", name_ru="Трипсы", name_en="Thrips",
        symptoms="Barglarda kumushrang-oqish dog'lar va mayda qora nuqtalar (chiqindilar); barglar buraladi, gul va "
                 "mevalar shakli buziladi.",
        causes="Mayda trips hasharotlari (Thysanoptera); issiq quruq havo va begona o'tlar ko'payishiga yordam beradi.",
        season="Yoz.",
        measures=["weed_control", "sticky_traps", "inspect_regularly", "beneficial_insects"]),
    "whitefly": dict(
        kind="pest", risk="medium", name_uz="Oqqanot", name_ru="Белокрылка", name_en="Whitefly",
        symptoms="Barg ostida mayda oq qanotli hasharotlar, tegilganda uchib chiqadi; barglar sarg'ayadi, yopishqoq shira "
                 "va qora mog'or paydo bo'ladi. Viruslarni tarqatadi.",
        causes="Bemisia tabaci, Trialeurodes vaporariorum; issiqxona va issiq havoda tez ko'payadi.",
        season="Yoz; issiqxonada yil bo'yi.",
        measures=["whitefly_control", "sticky_traps", "weed_control"]),
    "colorado-beetle": dict(
        kind="pest", risk="high", name_uz="Kolorado qo'ng'izi", name_ru="Колорадский жук", name_en="Colorado potato beetle",
        sci="Leptinotarsa decemlineata",
        symptoms="Barglarda yo'l-yo'l sariq-qora qo'ng'izlar va qizg'ish lichinkalar; barglar butunlay yeb qo'yiladi, "
                 "faqat tomirlar qoladi. Barg ostida to'q sariq tuxum to'plamlari.",
        causes="Leptinotarsa decemlineata; tuproqda qishlaydi, ituzumdoshlar (kartoshka, baqlajon, pomidor) bilan "
               "oziqlanadi.",
        season="May–avgust.",
        measures=["hand_picking", "rotation", "deep_plowing", "inspect_regularly"]),
    "bollworm": dict(
        kind="pest", risk="high", name_uz="Ko'sak qurti (g'o'za tunlami)", name_ru="Хлопковая совка",
        name_en="Cotton bollworm", sci="Helicoverpa armigera",
        symptoms="Qurtlar g'uncha, gul, ko'sak, so'ta va mevalarni teshib yeydi; zararlangan organlar to'kiladi yoki "
                 "chiriydi.",
        causes="Helicoverpa armigera kapalagi; ko'p ekinda oziqlanadi, mavsumda bir necha avlod beradi.",
        season="Iyun–sentabr.",
        measures=["pheromone_monitoring", "deep_plowing", "beneficial_insects", "weed_control"]),
    "alternaria": dict(
        kind="disease", risk="medium", name_uz="Alternarioz", name_ru="Альтернариоз", name_en="Alternaria blight",
        symptoms="Barglarda konsentrik halqali qo'ng'ir-qora dog'lar, atrofi sarg'aygan; dog'lar kattalashib barg "
                 "quriydi. Poya va mevada ham dog'lar bo'lishi mumkin.",
        causes="Alternaria turkumi zamburug'lari; o'simlik qoldiqlari va urug'da saqlanadi. Issiq havo, shudring, "
               "o'simlik zaifligi.",
        season="Yozning ikkinchi yarmi.",
        measures=FUNGAL + ["nitrogen_balance"]),
    "white-rot": dict(
        kind="disease", risk="medium", name_uz="Oq chirish (sklerotinioz)", name_ru="Белая гниль (склеротиниоз)",
        name_en="White mold", sci="Sclerotinia sclerotiorum",
        symptoms="Poya, savat yoki mevada oq paxtasimon mitseliy va qora qattiq sklerotsiylar; to'qimalar yumshab "
                 "chiriydi, o'simlik so'liydi.",
        causes="Sclerotinia sclerotiorum; sklerotsiylar tuproqda uzoq saqlanadi. Salqin nam havo, zich ekish.",
        season="Gullashdan keyin, nam havoda.",
        measures=["rotation", "airflow", "sanitation", "proper_irrigation"]),
    "flea-beetle": dict(
        kind="pest", risk="medium", name_uz="Yer burgalari", name_ru="Земляные блошки", name_en="Flea beetles",
        symptoms="Yosh barglarda mayda yumaloq teshiklar va g'alvirsimon yeyilgan joylar; issiq quruq kunlarda "
                 "ko'chatlar nobud bo'lishi mumkin.",
        causes="Mayda sakrovchi qo'ng'izlar (Phyllotreta, Chaetocnema); begona o'tlar va o'simlik qoldiqlarida qishlaydi.",
        season="Erta bahor – yoz boshi.",
        measures=["weed_control", "proper_irrigation", "sanitation"]),
    "broomrape": dict(
        kind="parasite", risk="high", name_uz="Shumg'iya", name_ru="Заразиха", name_en="Broomrape", sci="Orobanche spp.",
        symptoms="Ildizga yopishgan, bargsiz, sarg'ish-qo'ng'ir poyali parazit o'simliklar tuproqdan chiqadi; xo'jayin "
                 "o'simlik o'sishdan qoladi va hosili keskin kamayadi.",
        causes="Orobanche turlari; urug'lari tuproqda 10 yildan ortiq saqlanadi va xo'jayin ildizi ajratmalari bilan unadi.",
        season="Yozning ikkinchi yarmi.",
        measures=["remove_parasite", "rotation", "resistant"]),
    "dodder": dict(
        kind="parasite", risk="high", name_uz="Zarpechak", name_ru="Повилика", name_en="Dodder", sci="Cuscuta spp.",
        symptoms="O'simlikka sariq-to'q sariq ipsimon bargsiz poyalar o'ralib oladi va so'rg'ichlari bilan shirasini "
                 "so'radi; o'simlik zaiflashadi, maydon dog'-dog' bo'lib quriydi.",
        causes="Cuscuta turlari; urug'i tuproqda va ifloslangan urug'lik bilan tarqaladi.",
        season="Yoz.",
        measures=["certified_seed", "remove_parasite", "weed_control"]),
}


def D(crop: str, key: str, sci: str | None = None, **over) -> dict:
    """Instantiate a template for one crop."""
    t = dict(T[key])
    t.update(over)
    if sci:
        t["sci"] = sci
    return dict(slug=over.pop("slug", f"{crop}-{key}"), crop=crop, **{k: v for k, v in t.items() if k != "slug"})


def H(crop: str) -> dict:
    return dict(slug=f"{crop}-healthy", crop=crop, kind="healthy", name_uz="Sog'lom", name_ru="Здоровое растение",
                name_en="Healthy", risk="low")


def X(crop: str, slug: str, name_uz: str, name_ru: str, name_en: str, sci: str | None, symptoms: str, causes: str,
      season: str, measures: list[str], kind: str = "disease", risk: str = "medium", similar=None) -> dict:
    """A crop-specific problem written out in full."""
    return dict(slug=f"{crop}-{slug}", crop=crop, kind=kind, name_uz=name_uz, name_ru=name_ru, name_en=name_en,
                sci=sci, symptoms=symptoms, causes=causes, season=season, measures=measures, risk=risk,
                similar=similar or [])


def C(slug, uz, ru, en, category, description) -> dict:
    return dict(slug=slug, name_uz=uz, name_ru=ru, name_en=en, category=category, description_uz=description)


# ---------------------------------------------------------------- crops
CROPS_MORE = [
    # vegetables
    C("onion", "Piyoz", "Лук репчатый", "Onion", "vegetable",
      "Eng ko'p ekiladigan sabzavotlardan. Peronosporoz va saqlashdagi chirishlar asosiy muammo."),
    C("garlic", "Sarimsoq", "Чеснок", "Garlic", "vegetable",
      "Kuzgi va bahorgi ekiladi. Zang va tub chirishiga moyil; saqlash sharoiti muhim."),
    C("carrot", "Sabzi", "Морковь", "Carrot", "vegetable",
      "Palov va oshxona uchun asosiy sabzavot. Yengil tuproq va bir tekis sug'orishni yaxshi ko'radi."),
    C("cabbage", "Karam", "Капуста белокочанная", "Cabbage", "vegetable",
      "Erta va kechki navlari ekiladi. Zararkunandalar (kapalak qurtlari, shira, burgalar) ko'p uchraydi."),
    C("cauliflower", "Gulkaram", "Цветная капуста", "Cauliflower", "vegetable",
      "Karamdoshlar oilasidan; salqin havoni yaxshi ko'radi, issiqda boshi buziladi."),
    C("pepper", "Qalampir", "Перец", "Pepper", "vegetable",
      "Bulg'or (shirin) va achchiq qalampir. Issiqsevar; so'lish kasalliklari va fitoftorozga moyil."),
    C("eggplant", "Baqlajon", "Баклажан", "Eggplant", "vegetable",
      "Issiqsevar ituzumdosh. Vertitsillyoz, kolorado qo'ng'izi va kanalar asosiy muammo."),
    C("beet", "Lavlagi", "Свёкла", "Beet", "vegetable",
      "Osh lavlagi va qand lavlagi. Barg dog'lanishi (tserkosporoz) keng tarqalgan."),
    C("radish", "Turp (rediska)", "Редис / редька", "Radish", "vegetable",
      "Tez pishar sabzavot; erta bahorda yer burgalari jiddiy zarar yetkazadi."),
    C("zucchini", "Kabachok (qovoqcha)", "Кабачок", "Zucchini", "melon",
      "Qovoqdoshlardan; un-shudring va mozaika viruslariga moyil."),
    C("pumpkin", "Qovoq", "Тыква", "Pumpkin", "melon",
      "Qovoqdoshlar oilasi; issiqsevar, keng maydon talab qiladi."),
    C("melon", "Qovun", "Дыня", "Melon", "melon",
      "O'zbekistonning mashhur poliz ekini. Qovun pashshasi, un-shudring va so'lish asosiy xavf."),
    C("watermelon", "Tarvuz", "Арбуз", "Watermelon", "melon",
      "Poliz ekini; issiq va quruq havoni yaxshi ko'radi. Antraknoz va fuzariozga moyil."),
    C("lettuce", "Salat", "Салат", "Lettuce", "herb",
      "Barg sabzavoti; salqin havoda yaxshi o'sadi. Soxta un-shudring va shira asosiy muammo."),
    C("spinach", "Ismaloq", "Шпинат", "Spinach", "herb",
      "Tez pishar barg sabzavoti; bahor va kuzda ekiladi."),
    C("dill", "Ukrop (shivit)", "Укроп", "Dill", "herb",
      "Ziravor ko'kat; shira va un-shudringga moyil."),
    C("coriander", "Kashnich", "Кинза (кориандр)", "Coriander", "herb",
      "Ziravor ko'kat va urug'i uchun ekiladi."),
    C("parsley", "Petrushka", "Петрушка", "Parsley", "herb",
      "Barg va ildiz petrushkasi; barg dog'lanishiga moyil."),
    # legumes
    C("bean", "Loviya", "Фасоль", "Common bean", "legume",
      "Don va ko'k dukkak uchun ekiladi. Antraknoz, bakterioz va zang uchraydi."),
    C("pea", "Ko'k no'xat", "Горох", "Pea", "legume",
      "Salqinsevar dukkakli; un-shudring va askoxitozga moyil."),
    C("chickpea", "No'xat", "Нут", "Chickpea", "legume",
      "Lalmi va sug'oriladigan yerlarda ekiladi. Askoxitoz eng xavfli kasalligi."),
    C("mungbean", "Mosh", "Маш", "Mung bean", "legume",
      "Takroriy ekin sifatida keng ekiladi; issiqsevar, qisqa muddatda pishadi."),
    C("soybean", "Soya", "Соя", "Soybean", "legume",
      "Oqsil va yog' uchun ekiladi; bakterioz va ildiz chirishiga moyil."),
    C("peanut", "Yeryong'oq", "Арахис", "Peanut", "legume",
      "Yengil qumloq tuproqda yaxshi o'sadi; barg dog'lanishi uchraydi."),
    C("alfalfa", "Beda", "Люцерна", "Alfalfa", "forage",
      "Asosiy yem-xashak ekini, tuproqni azotga boyitadi. Beda uzunburuni va zarpechak jiddiy muammo."),
    # grains
    C("barley", "Arpa", "Ячмень", "Barley", "grain",
      "Don va yem uchun ekiladi; bug'doyga nisbatan sho'rga chidamliroq."),
    C("corn", "Makkajo'xori", "Кукуруза", "Maize (corn)", "grain",
      "Don va silos uchun ekiladi. Pufakli qorakuya va poya parvonasi asosiy muammo."),
    C("rice", "Sholi", "Рис", "Rice", "grain",
      "Suv bostirib yetishtiriladi; pirikulyarioz eng xavfli kasalligi."),
    C("sorghum", "Jo'xori", "Сорго (джугара)", "Sorghum", "grain",
      "Qurg'oqchilik va sho'rga chidamli don-yem ekini."),
    # technical
    C("cotton", "G'o'za (paxta)", "Хлопчатник", "Cotton", "technical",
      "Asosiy texnik ekin. Vilt (vertitsillyoz), gommoz va ko'sak qurti eng katta xavf."),
    C("sunflower", "Kungaboqar", "Подсолнечник", "Sunflower", "technical",
      "Moyli ekin. Shumg'iya, soxta un-shudring va oq chirish asosiy muammo."),
    C("sesame", "Kunjut", "Кунжут", "Sesame", "technical",
      "Issiqsevar moyli ekin; fuzarioz so'lishga moyil."),
    # fruit trees
    C("pear", "Nok", "Груша", "Pear", "fruit",
      "Urug'li meva daraxti. Bakterial kuyish, parsha va nok bargburgasi asosiy muammo."),
    C("quince", "Behi", "Айва", "Quince", "fruit",
      "Urug'li meva; bakterial kuyish va moniliozga moyil."),
    C("apricot", "O'rik", "Абрикос", "Apricot", "fruit",
      "O'zbekistonning asosiy danakli mevasi. Monilioz va klyasterosporioz eng ko'p uchraydi."),
    C("peach", "Shaftoli", "Персик", "Peach", "fruit",
      "Danakli meva; bahorda barg burishishi (jingalaklik) asosiy kasallik."),
    C("cherry", "Gilos", "Черешня", "Sweet cherry", "fruit",
      "Erta pishar danakli meva; gilos pashshasi va kokkomikozga moyil."),
    C("sourcherry", "Olcha", "Вишня", "Sour cherry", "fruit",
      "Danakli meva; kokkomikoz va monilioz ko'p uchraydi."),
    C("plum", "Olxo'ri", "Слива", "Plum", "fruit",
      "Danakli meva; qizil dog'lanish va meva xaltasi kasalliklari uchraydi."),
    C("pomegranate", "Anor", "Гранат", "Pomegranate", "fruit",
      "Subtropik meva; qishda ko'mib qo'yiladi. Mevaning yorilishi va chirishi asosiy muammo."),
    C("fig", "Anjir", "Инжир", "Fig", "fruit",
      "Subtropik meva; zang va qalqondorlar uchraydi."),
    C("persimmon", "Xurmo", "Хурма", "Persimmon", "fruit",
      "Kech pishar subtropik meva; barg dog'lanishi va qalqondorlar uchraydi."),
    C("mulberry", "Tut", "Шелковица (тут)", "Mulberry", "fruit",
      "Mevasi va ipakchilik uchun bargi qadrli. Tut parvonasi pillachilikka katta zarar yetkazadi."),
    C("lemon", "Limon", "Лимон", "Lemon", "fruit",
      "Asosan limonariy va issiqxonalarda yetishtiriladi; qalqondorlar va kanalar asosiy zararkunanda."),
    # nuts
    C("walnut", "Yong'oq", "Грецкий орех", "Walnut", "nut",
      "Yirik daraxt; bakterioz, antraknoz va olma qurti mevaga zarar yetkazadi."),
    C("almond", "Bodom", "Миндаль", "Almond", "nut",
      "Qurg'oqchilikka chidamli; klyasterosporioz va bodom urug'xo'ri uchraydi."),
    C("pistachio", "Pista", "Фисташка", "Pistachio", "nut",
      "Lalmi yerlar daraxti; barg dog'lanishi va pista bargburgasi uchraydi."),
    # berries
    C("strawberry", "Qulupnay", "Клубника (земляника садовая)", "Strawberry", "berry",
      "Erta pishar rezavor meva; kulrang chirish va barg dog'lanishiga moyil."),
    C("raspberry", "Malina", "Малина", "Raspberry", "berry",
      "Rezavor meva; antraknoz va kulrang chirish uchraydi."),
]

# ---------------------------------------------------------------- diseases of the new crops
DISEASES_MORE = [
    # onion
    H("onion"),
    D("onion", "downy-mildew", "Peronospora destructor"),
    X("onion", "neck-rot", "Bo'yin chirishi", "Шейковая гниль", "Neck rot", "Botrytis allii",
      "Saqlash davrida piyoz bo'yni yumshab qo'ng'irlashadi, tangachalar orasida kulrang mog'or paydo bo'ladi; "
      "piyozboshlar ichkaridan chiriydi.",
      "Botrytis allii zamburug'i; yig'im paytidagi nam havo, bo'yni yaxshi qurimagan va jarohatlangan piyozlar.",
      "Yig'im va saqlash davri.", ["harvest_timely", "storage_dry", "sanitation"]),
    X("onion", "onion-fly", "Piyoz pashshasi", "Луковая муха", "Onion fly", "Delia antiqua",
      "Barglar sarg'ayib so'liydi, piyozbosh ichida oq qurtlar bo'ladi, piyoz chiriydi.",
      "Delia antiqua pashshasi; tuproqda g'umbak holida qishlaydi, tuxumini o'simlik yoniga qo'yadi.",
      "May–iyun.", ["rotation", "deep_plowing", "sowing_time"], kind="pest"),
    D("onion", "thrips", "Thrips tabaci"),
    # garlic
    H("garlic"),
    D("garlic", "rust", "Puccinia allii"),
    X("garlic", "basal-rot", "Tub chirishi (fuzarioz)", "Фузариозная донцевая гниль", "Fusarium basal rot",
      "Fusarium oxysporum f. sp. cepae",
      "Barg uchlari sarg'ayib quriydi, piyozbosh tubi yumshaydi, ildizlar chiriydi; tub qismida oq-pushti mog'or.",
      "Fusarium zamburug'lari; tuproq va ekish materiali orqali yuqadi, issiq tuproqda kuchayadi.",
      "Yozning issiq davri va saqlash.", ["rotation", "certified_seed", "storage_dry"]),
    # carrot
    H("carrot"),
    D("carrot", "alternaria", "Alternaria dauci", name_uz="Alternarioz (qora dog'lanish)"),
    X("carrot", "carrot-fly", "Sabzi pashshasi", "Морковная муха", "Carrot fly", "Psila rosae",
      "Barglar qizg'ish-binafsha tus olib so'liydi; ildizmevada qo'ng'ir yo'llar va qurtlar bo'ladi, sabzi tovarlik "
      "sifatini yo'qotadi.",
      "Psila rosae pashshasi; tuproqda qishlaydi, tuxumini ildiz bo'g'ziga qo'yadi.",
      "May–iyun va avgust (ikki avlod).", ["rotation", "sowing_time", "weed_control"], kind="pest"),
    D("carrot", "root-rot", name_uz="Ildizmeva chirishi"),
    # cabbage
    H("cabbage"),
    X("cabbage", "black-rot", "Qora chirish (bakterioz)", "Сосудистый бактериоз", "Black rot",
      "Xanthomonas campestris pv. campestris",
      "Barg chetidan \"V\" shaklida sarg'ayish boshlanadi, tomirlar qorayadi; bosh kesilganda tomirlar qora nuqtalar "
      "ko'rinishida.",
      "Xanthomonas campestris bakteriyasi; urug' va o'simlik qoldiqlari orqali yuqadi, issiq yomg'irli havoda tarqaladi.",
      "Yoz.", ["certified_seed", "rotation", "sanitation", "drip"], risk="high"),
    X("cabbage", "clubroot", "Kila", "Кила", "Clubroot", "Plasmodiophora brassicae",
      "Ildizlarda turli kattalikdagi bo'rtiq va shishlar paydo bo'ladi; o'simlik kunduzi so'liydi, o'sishdan qoladi.",
      "Plasmodiophora brassicae; tuproqda ko'p yil saqlanadi, nordon va nam tuproqda kuchayadi.",
      "Butun mavsum.", ["rotation", "proper_irrigation", "healthy_seedlings"], risk="high"),
    X("cabbage", "cabbage-butterfly", "Karam oq kapalagi", "Капустная белянка", "Cabbage white butterfly",
      "Pieris brassicae",
      "Qurtlar to'da bo'lib barglarni yeydi, faqat yo'g'on tomirlar qoladi; bosh ifloslanadi.",
      "Pieris brassicae kapalagi; tuxumini barg ostiga to'p-to'p qo'yadi, mavsumda 2–3 avlod.",
      "Iyun–sentabr.", ["hand_picking", "beneficial_insects", "inspect_regularly"], kind="pest"),
    D("cabbage", "aphids", "Brevicoryne brassicae", name_uz="Karam shirasi"),
    D("cabbage", "flea-beetle", "Phyllotreta spp."),
    # cauliflower
    H("cauliflower"),
    D("cauliflower", "downy-mildew", "Hyaloperonospora parasitica"),
    D("cauliflower", "aphids", "Brevicoryne brassicae"),
    # pepper
    H("pepper"),
    X("pepper", "phytophthora", "Fitoftoroz (qalampir)", "Фитофтороз перца", "Phytophthora blight",
      "Phytophthora capsici",
      "Ildiz bo'g'zi qorayib o'simlik to'satdan so'liydi; barg va mevalarda suvli qo'ng'ir dog'lar, nam havoda oq "
      "g'ubor.",
      "Phytophthora capsici; tuproqda saqlanadi, ortiqcha sug'orish va suv to'planishi kuchaytiradi.",
      "Yoz, ko'p sug'orilganda.", ["proper_irrigation", "rotation", "drip", "remove_infected_plants"], risk="high"),
    D("pepper", "verticillium-wilt"),
    D("pepper", "bacterial-blight", "Xanthomonas euvesicatoria", name_uz="Bakterial dog'lanish"),
    D("pepper", "aphids", "Myzus persicae"),
    # eggplant
    H("eggplant"),
    D("eggplant", "verticillium-wilt"),
    D("eggplant", "colorado-beetle"),
    D("eggplant", "spider-mite"),
    D("eggplant", "whitefly"),
    # beet
    H("beet"),
    D("beet", "leaf-spot", "Cercospora beticola", name_uz="Tserkosporoz (barg dog'lanishi)", name_ru="Церкоспороз"),
    D("beet", "root-rot", name_uz="Ildiz chirishi (korneed)"),
    D("beet", "flea-beetle", "Chaetocnema spp.", name_uz="Lavlagi burgasi"),
    # radish
    H("radish"),
    D("radish", "flea-beetle", "Phyllotreta spp."),
    D("radish", "downy-mildew", "Hyaloperonospora parasitica"),
    # zucchini, pumpkin
    H("zucchini"),
    D("zucchini", "powdery-mildew", "Podosphaera xanthii"),
    D("zucchini", "mosaic-virus", "Cucumber mosaic virus, Zucchini yellow mosaic virus"),
    D("zucchini", "gray-mold"),
    H("pumpkin"),
    D("pumpkin", "powdery-mildew", "Podosphaera xanthii"),
    D("pumpkin", "mosaic-virus", "Cucumber mosaic virus"),
    D("pumpkin", "aphids", "Aphis gossypii", name_uz="Poliz shirasi"),
    # melon
    H("melon"),
    D("melon", "powdery-mildew", "Podosphaera xanthii, Golovinomyces cichoracearum"),
    D("melon", "fusarium-wilt", "Fusarium oxysporum f. sp. melonis"),
    X("melon", "melon-fly", "Qovun pashshasi", "Дынная муха", "Melon fly", "Myiopardalis pardalina",
      "Mevada mayda nuqtasimon teshiklar paydo bo'ladi, ichida qurtlar ko'payadi; meva ichkaridan chiriydi va "
      "yaroqsiz bo'ladi.",
      "Myiopardalis pardalina pashshasi; tuproqda g'umbak holida qishlaydi, tuxumini yosh meva po'stiga qo'yadi. "
      "Karantin zararkunanda.",
      "Iyun–avgust.", ["collect_fallen_fruit", "deep_plowing", "inspect_regularly"], kind="pest", risk="high"),
    D("melon", "anthracnose", "Colletotrichum orbiculare"),
    D("melon", "aphids", "Aphis gossypii", name_uz="Poliz shirasi"),
    # watermelon
    H("watermelon"),
    D("watermelon", "anthracnose", "Colletotrichum orbiculare"),
    D("watermelon", "fusarium-wilt", "Fusarium oxysporum f. sp. niveum"),
    D("watermelon", "aphids", "Aphis gossypii", name_uz="Poliz shirasi"),
    # leafy greens & herbs
    H("lettuce"),
    D("lettuce", "downy-mildew", "Bremia lactucae"),
    D("lettuce", "aphids"),
    D("lettuce", "gray-mold"),
    H("spinach"),
    D("spinach", "downy-mildew", "Peronospora effusa"),
    D("spinach", "aphids"),
    H("dill"),
    D("dill", "powdery-mildew", "Erysiphe heraclei"),
    D("dill", "aphids"),
    H("coriander"),
    D("coriander", "powdery-mildew", "Erysiphe heraclei"),
    D("coriander", "aphids"),
    H("parsley"),
    D("parsley", "leaf-spot", "Septoria petroselini", name_uz="Septorioz (barg dog'lanishi)", name_ru="Септориоз"),
    D("parsley", "aphids"),
    # bean
    H("bean"),
    D("bean", "anthracnose", "Colletotrichum lindemuthianum"),
    D("bean", "bacterial-blight", "Xanthomonas phaseoli"),
    D("bean", "rust", "Uromyces appendiculatus"),
    D("bean", "spider-mite"),
    # pea
    H("pea"),
    D("pea", "powdery-mildew", "Erysiphe pisi"),
    X("pea", "ascochyta", "Askoxitoz", "Аскохитоз", "Ascochyta blight", "Ascochyta pisi, Peyronellaea pinodes",
      "Barg, poya va dukkaklarda qo'ng'ir hoshiyali och dog'lar, markazida mayda qora nuqtalar; urug'lar dog'li va "
      "puch bo'ladi.",
      "Ascochyta zamburug'lari; urug' va o'simlik qoldiqlarida saqlanadi, yomg'irli havoda tarqaladi.",
      "Bahor oxiri – yoz boshi.", ["certified_seed", "rotation", "sanitation"]),
    X("pea", "pea-weevil", "No'xat donxo'ri", "Гороховая зерновка", "Pea weevil", "Bruchus pisorum",
      "Lichinkalar don ichini yeydi; zararlangan donlarda yumaloq teshiklar, unuvchanlik va sifat pasayadi.",
      "Bruchus pisorum qo'ng'izi; omborda va dalada qishlaydi, tuxumini yosh dukkaklarga qo'yadi.",
      "Gullash va dukkak hosil bo'lishi davri; saqlash.", ["harvest_timely", "storage_dry", "certified_seed"],
      kind="pest"),
    # chickpea
    H("chickpea"),
    X("chickpea", "ascochyta", "Askoxitoz", "Аскохитоз нута", "Ascochyta blight", "Ascochyta rabiei",
      "Barg, poya va dukkaklarda konsentrik halqali qo'ng'ir dog'lar, markazida qora nuqtalar; poya sinadi, "
      "o'simliklar to'p-to'p bo'lib quriydi.",
      "Ascochyta rabiei; urug' va o'simlik qoldiqlari orqali yuqadi, salqin yomg'irli bahorda kuchayadi.",
      "Bahor (aprel–may).", ["certified_seed", "rotation", "sanitation", "resistant"], risk="high"),
    D("chickpea", "fusarium-wilt", "Fusarium oxysporum f. sp. ciceris"),
    D("chickpea", "bollworm", name_uz="No'xat ko'sak qurti"),
    # mung bean
    H("mungbean"),
    D("mungbean", "powdery-mildew", "Erysiphe polygoni"),
    D("mungbean", "leaf-spot", "Cercospora canescens", name_uz="Tserkosporoz", name_ru="Церкоспороз"),
    X("mungbean", "yellow-mosaic", "Sariq mozaika virusi", "Вирус жёлтой мозаики маша", "Mungbean yellow mosaic",
      "Mungbean yellow mosaic virus",
      "Barglarda sariq va yashil dog'lar aralash mozaika, keyin barglar butunlay sarg'ayadi; dukkaklar kam va mayda.",
      "Begomovirus; oqqanot (Bemisia tabaci) orqali tarqaladi.",
      "Yoz, oqqanot ko'paygan davr.", ["remove_infected_plants", "whitefly_control", "resistant"], kind="virus",
      risk="high"),
    # soybean
    H("soybean"),
    D("soybean", "bacterial-blight", "Pseudomonas savastanoi pv. glycinea"),
    D("soybean", "root-rot"),
    D("soybean", "spider-mite"),
    # peanut
    H("peanut"),
    D("peanut", "leaf-spot", "Cercospora arachidicola", name_uz="Tserkosporoz", name_ru="Церкоспороз"),
    X("peanut", "southern-blight", "Janubiy chirish (sklerotsioz)", "Южная склероциальная гниль", "Southern blight",
      "Athelia rolfsii (Sclerotium rolfsii)",
      "Poya asosida va dukkaklarda oq ipsimon mog'or va mayda xantal donasidek sklerotsiylar; o'simlik so'lib "
      "quriydi, dukkaklar chiriydi.",
      "Athelia rolfsii; tuproqda saqlanadi, issiq nam sharoitda kuchayadi.",
      "Yozning issiq davri.", ["rotation", "deep_plowing", "sanitation"]),
    # alfalfa
    H("alfalfa"),
    D("alfalfa", "downy-mildew", "Peronospora aestivalis"),
    X("alfalfa", "alfalfa-weevil", "Beda uzunburuni (fitonomus)", "Люцерновый долгоносик", "Alfalfa weevil",
      "Hypera postica",
      "Lichinkalar uchki barg va kurtaklarni yeydi, barglar teshikli bo'ladi; kuchli zararlanishda maydon "
      "kulrang-oqish tus oladi, hosil keskin kamayadi.",
      "Hypera postica; voyaga yetgan qo'ng'izlar o'simlik qoldiqlarida qishlaydi.",
      "Aprel–may (birinchi o'rim).", ["harvest_timely", "beneficial_insects", "inspect_regularly"], kind="pest",
      risk="high"),
    D("alfalfa", "dodder", "Cuscuta spp."),
    # barley
    H("barley"),
    X("barley", "net-blotch", "To'rsimon dog'lanish", "Сетчатая пятнистость", "Net blotch", "Pyrenophora teres",
      "Barglarda to'rsimon chiziqlar hosil qiluvchi qo'ng'ir dog'lar, atrofi sarg'aygan; barglar erta quriydi.",
      "Pyrenophora teres; o'simlik qoldiqlari va urug'da saqlanadi, salqin nam bahorda kuchayadi.",
      "Bahor.", ["rotation", "certified_seed", "sanitation", "resistant"]),
    D("barley", "smut", "Ustilago nuda", name_uz="Chang qorakuya"),
    D("barley", "rust", "Puccinia hordei", name_uz="Mitti zang"),
    D("barley", "powdery-mildew", "Blumeria graminis f. sp. hordei"),
    # corn
    H("corn"),
    X("corn", "common-smut", "Pufakli qorakuya", "Пузырчатая головня", "Common smut", "Ustilago maydis",
      "So'ta, poya, barg va ro'vakda turli kattalikdagi oq-kulrang pufaklar paydo bo'ladi; ichi qora spora changi "
      "bilan to'lgan.",
      "Ustilago maydis; sporalar tuproqda saqlanadi, jarohatlar (do'l, zararkunanda) orqali kiradi.",
      "Yozning issiq davri.", ["sanitation", "rotation", "resistant", "certified_seed"], risk="medium"),
    X("corn", "corn-borer", "Poya parvonasi", "Стеблевой мотылёк", "European corn borer", "Ostrinia nubilalis",
      "Qurtlar poya va so'ta ichida yo'llar ochadi; poya sinadi, so'talar osilib qoladi, teshiklar atrofida burg'i "
      "uni ko'rinadi.",
      "Ostrinia nubilalis kapalagi; poya qoldiqlarida qishlaydi.",
      "Iyun–avgust.", ["deep_plowing", "sanitation", "pheromone_monitoring", "beneficial_insects"], kind="pest",
      risk="high"),
    D("corn", "bollworm"),
    # rice
    H("rice"),
    X("rice", "blast", "Pirikulyarioz", "Пирикуляриоз", "Rice blast", "Pyricularia oryzae (Magnaporthe oryzae)",
      "Barglarda olmos shaklidagi, markazi kulrang, cheti qo'ng'ir dog'lar; ro'vak bo'yni qorayib chiriydi va ro'vak "
      "puch qoladi.",
      "Pyricularia oryzae zamburug'i; ortiqcha azot, qalin ekish va harorat farqlari kuchaytiradi.",
      "Iyul–avgust.", ["nitrogen_balance", "certified_seed", "resistant", "sanitation"], risk="high"),
    X("rice", "brown-spot", "Qo'ng'ir dog'lanish (gelmintosporioz)", "Бурая пятнистость", "Brown spot",
      "Bipolaris oryzae",
      "Barglarda va don qobig'ida oval qo'ng'ir dog'lar, atrofi sarg'aygan; don sifati pasayadi.",
      "Bipolaris oryzae; urug' orqali yuqadi, o'g'it yetishmovchiligida kuchayadi.",
      "Yozning ikkinchi yarmi.", ["certified_seed", "nitrogen_balance", "sanitation"]),
    # sorghum
    H("sorghum"),
    D("sorghum", "smut", "Sporisorium sorghi", name_uz="Qattiq qorakuya"),
    D("sorghum", "aphids", "Melanaphis sacchari"),
    # cotton
    H("cotton"),
    D("cotton", "verticillium-wilt", name_uz="Vilt (vertitsillyoz so'lish)", risk="high"),
    X("cotton", "gummosis", "Gommoz (bakterioz)", "Гоммоз хлопчатника", "Bacterial blight of cotton",
      "Xanthomonas citri pv. malvacearum",
      "Urug'palla va barglarda burchakli suvli, keyin qoramtir dog'lar; poya qorayadi (\"qora poya\"), "
      "ko'saklarda moysimon botiq dog'lar, tola sifati buziladi.",
      "Xanthomonas bakteriyasi; urug' va o'simlik qoldiqlari orqali yuqadi, yomg'ir va sug'orish suvi bilan tarqaladi.",
      "May–avgust.", ["certified_seed", "rotation", "sanitation", "resistant"], risk="high"),
    X("cotton", "black-root-rot", "Qora ildiz chirishi", "Чёрная корневая гниль", "Black root rot",
      "Berkeleyomyces basicola (Thielaviopsis basicola)",
      "Nihollar o'sishdan qoladi, ildizlar qorayib chiriydi; urug'palla sarg'ayadi, ko'chatlar siyraklashadi.",
      "Berkeleyomyces basicola; sovuq va nam tuproqda, erta ekishda kuchayadi.",
      "Erta bahor (nihol davri).", ["sowing_time", "rotation", "proper_irrigation"]),
    D("cotton", "bollworm"),
    D("cotton", "spider-mite"),
    D("cotton", "aphids", "Aphis gossypii, Acyrthosiphon gossypii", name_uz="G'o'za shirasi"),
    D("cotton", "whitefly"),
    # sunflower
    H("sunflower"),
    D("sunflower", "downy-mildew", "Plasmopara halstedii"),
    D("sunflower", "white-rot"),
    D("sunflower", "broomrape", "Orobanche cumana"),
    D("sunflower", "rust", "Puccinia helianthi"),
    # sesame
    H("sesame"),
    D("sesame", "fusarium-wilt", "Fusarium oxysporum f. sp. sesami"),
    D("sesame", "leaf-spot", "Cercospora sesami", name_uz="Tserkosporoz", name_ru="Церкоспороз"),
    D("sesame", "aphids"),
    # pear
    H("pear"),
    X("pear", "scab", "Nok parshasi", "Парша груши", "Pear scab", "Venturia pirina",
      "Barg, novda va mevalarda zaytun-qora baxmalsimon dog'lar; mevalar yoriladi va shakli buziladi.",
      "Venturia pirina; to'kilgan barglarda qishlaydi, bahorgi yomg'irlarda yuqadi.",
      "Bahor va yomg'irli yoz.", ["sanitation", "airflow", "resistant"], similar=["apple-scab"]),
    D("pear", "fire-blight"),
    X("pear", "psylla", "Nok bargburgasi", "Грушевая медяница", "Pear psylla", "Cacopsylla pyri",
      "Barg va novdalarda ko'p miqdorda yopishqoq shira va qora mog'or; barglar sarg'ayib to'kiladi, mevalar "
      "maydalashadi.",
      "Cacopsylla pyri; po'stloq yoriqlarida qishlaydi, mavsumda bir necha avlod beradi.",
      "Bahor–yoz.", ["pruning_sanitation", "beneficial_insects", "nitrogen_balance"], kind="pest"),
    D("pear", "codling-moth"),
    # quince
    H("quince"),
    D("quince", "fire-blight"),
    D("quince", "monilia", "Monilinia linhartiana"),
    X("quince", "leaf-blight", "Behi bargi qo'ng'ir dog'lanishi", "Бурая пятнистость айвы", "Quince leaf blight",
      "Diplocarpon mespili",
      "Barglarda mayda qizil-qo'ng'ir dog'lar, keyin qo'shilib barg sarg'ayadi va yoz o'rtasida to'kiladi; mevalarda "
      "qoramtir dog'lar.",
      "Diplocarpon mespili; to'kilgan barglarda qishlaydi, yomg'irli bahorda kuchayadi.",
      "Bahor oxiri – yoz.", TREE_FUNGAL),
    # apricot
    H("apricot"),
    D("apricot", "monilia", "Monilinia laxa"),
    D("apricot", "shot-hole"),
    D("apricot", "gummosis"),
    D("apricot", "aphids"),
    # peach
    H("peach"),
    X(
        "peach", "leaf-curl", "Barg burishishi (jingalaklik)", "Курчавость листьев персика", "Peach leaf curl",
        "Taphrina deformans",
        "Bahorda yosh barglar qalinlashadi, burishib-jingalaklanadi va qizg'ish-sarg'ish tusga kiradi; keyin oq g'ubor "
        "bilan qoplanib to'kiladi. Novdalar zaiflashadi, hosil kamayadi.",
        "Taphrina deformans zamburug'i; kurtak tangachalarida qishlaydi. Barg yozilish davridagi salqin nam havo.",
        "Erta bahor (kurtak yozilishi).", ["pruning_sanitation", "sanitation", "resistant"], risk="high"),
    D("peach", "powdery-mildew", "Podosphaera pannosa"),
    D("peach", "monilia", "Monilinia fructicola, M. laxa"),
    D("peach", "shot-hole"),
    # cherry & sour cherry
    H("cherry"),
    X("cherry", "coccomycosis", "Kokkomikoz", "Коккомикоз", "Cherry leaf spot", "Blumeriella jaapii",
      "Barg ustida mayda qizg'ish-qo'ng'ir dog'lar, ostida oq-pushti g'ubor; barglar yozning o'rtasida sarg'ayib "
      "to'kiladi, daraxt qishga zaif kiradi.",
      "Blumeriella jaapii; to'kilgan barglarda qishlaydi, yomg'irli bahor-yozda kuchayadi.",
      "May–iyul.", TREE_FUNGAL, risk="high"),
    # local growers' terms (CherryLeaf-KG, Uch-Qo'rg'on): Chirish = brown rot, Teshik = shot hole, Sarik = chlorosis
    D("cherry", "monilia", "Monilinia laxa", name_uz="Monilioz (chirish)"),
    D("cherry", "shot-hole", name_uz="Klyasterosporioz (teshik)", similar=["cherry-coccomycosis"]),
    X("cherry", "chlorosis", "Xloroz (sarik)", "Хлороз", "Leaf chlorosis", None,
      "Barglar tomirlar orasidan sarg'ayadi (tomirlar uzoq yashil qoladi), avval yosh barglarda; og'ir holatda "
      "barg chetlari qurib, o'sish sekinlashadi. Dog' yoki g'ubor bo'lmaydi — bu yuqumli kasallik emas.",
      "Temir yoki azot yetishmasligi (ko'pincha karbonatli, sho'r yoki zich tuproqda), ortiqcha sug'orish va ildiz "
      "shikastlanishi. Tuproq tahlili bilan aniqlanadi.",
      "Bahor oxiri – yoz.", ["nitrogen_balance", "proper_irrigation", "inspect_regularly"], kind="disorder", risk="low",
      similar=["cherry-coccomycosis"]),
    X("cherry", "cherry-fly", "Gilos pashshasi", "Вишнёвая муха", "Cherry fruit fly", "Rhagoletis cerasi",
      "Pishgan mevalarda qurtlar bo'ladi, mevalar yumshab, qorayib chiriydi va to'kiladi.",
      "Rhagoletis cerasi; tuproqda g'umbak holida qishlaydi, tuxumini pishayotgan mevaga qo'yadi.",
      "May–iyun.", ["collect_fallen_fruit", "sticky_traps", "deep_plowing", "harvest_timely"], kind="pest", risk="high"),
    H("sourcherry"),
    X("sourcherry", "coccomycosis", "Kokkomikoz", "Коккомикоз", "Cherry leaf spot", "Blumeriella jaapii",
      "Barg ustida mayda qizg'ish-qo'ng'ir dog'lar, ostida oq-pushti g'ubor; barglar yozning o'rtasida sarg'ayib "
      "to'kiladi, daraxt qishga zaif kiradi.",
      "Blumeriella jaapii; to'kilgan barglarda qishlaydi, yomg'irli bahor-yozda kuchayadi.",
      "May–iyul.", TREE_FUNGAL, risk="high", similar=["cherry-coccomycosis"]),
    D("sourcherry", "monilia", "Monilinia laxa"),
    D("sourcherry", "aphids", "Myzus cerasi", name_uz="Olcha shirasi"),
    # plum
    H("plum"),
    X("plum", "red-spot", "Qizil dog'lanish (polistigmoz)", "Полистигмоз (красная пятнистость)", "Red leaf spot",
      "Polystigma rubrum",
      "Barglarda sarg'ish, keyin qalinlashgan qizil-to'q sariq dog'lar; kuchli zararlanishda barglar erta to'kiladi.",
      "Polystigma rubrum; to'kilgan barglarda qishlaydi, gullashdan keyingi yomg'irlarda yuqadi.",
      "Bahor oxiri – yoz.", TREE_FUNGAL),
    X("plum", "plum-pocket", "Meva xaltasi (taphrinoz)", "Кармашки сливы", "Plum pocket", "Taphrina pruni",
      "Yosh mevalar cho'zilib, danaksiz, bo'sh \"xalta\" shakliga kiradi, ustida oq g'ubor; keyin qurib to'kiladi.",
      "Taphrina pruni; kurtaklarda qishlaydi, gullash paytidagi salqin nam havoda yuqadi.",
      "Bahor (gullashdan keyin).", ["pruning_sanitation", "collect_fallen_fruit", "resistant"]),
    D("plum", "monilia", "Monilinia fructigena, M. laxa"),
    D("plum", "aphids", "Hyalopterus pruni", name_uz="Olxo'ri shirasi"),
    # pomegranate
    H("pomegranate"),
    X("pomegranate", "fruit-rot", "Meva chirishi", "Гниль плодов граната", "Fruit rot",
      "Alternaria alternata, Aspergillus niger, Botrytis cinerea",
      "Meva ichida qora yoki kulrang chirish, tashqaridan po'st qoraygan yoki yumshagan bo'lishi mumkin; donlar "
      "qorayadi.",
      "Gul bo'g'zi va yoriqlar orqali kiradigan zamburug'lar; gullash va pishish davridagi yomg'ir, meva yorilishi.",
      "Yoz oxiri – kuz (pishish va saqlash).", ["collect_fallen_fruit", "harvest_timely", "proper_irrigation"]),
    X("pomegranate", "fruit-cracking", "Mevaning yorilishi", "Растрескивание плодов", "Fruit cracking", None,
      "Mevalar pishish davrida yoriladi; yoriqlarga zamburug'lar va zararkunandalar tushib, meva chiriydi.",
      "Notekis sug'orish (qurg'oqchilikdan keyin ko'p suv berish), keskin harorat farqlari, kalsiy va bor "
      "yetishmasligi.",
      "Avgust–oktabr.", ["proper_irrigation", "harvest_timely"], kind="disorder"),
    X("pomegranate", "fruit-moth", "Anor parvonasi", "Гранатовая плодожорка", "Pomegranate fruit moth",
      "Euzophera punicaella",
      "Qurtlar meva ichiga kirib donlarni yeydi; teshiklar atrofida chiqindilar, meva chiriydi.",
      "Euzophera punicaella; po'stloq ostida va to'kilgan mevalarda qishlaydi.",
      "Iyun–sentabr.", ["collect_fallen_fruit", "pruning_sanitation", "trapping_bands"], kind="pest", risk="high"),
    D("pomegranate", "aphids", "Aphis punicae", name_uz="Anor shirasi"),
    # fig
    H("fig"),
    D("fig", "rust", "Cerotelium fici"),
    D("fig", "mosaic-virus", "Fig mosaic virus", name_uz="Anjir mozaikasi"),
    D("fig", "scale-insects"),
    # persimmon
    H("persimmon"),
    D("persimmon", "leaf-spot", "Cercospora kaki", name_uz="Tserkosporoz", name_ru="Церкоспороз"),
    D("persimmon", "scale-insects"),
    # mulberry
    H("mulberry"),
    D("mulberry", "leaf-spot", "Mycosphaerella mori", name_uz="Tut bargi dog'lanishi (silindrosporioz)"),
    D("mulberry", "powdery-mildew", "Phyllactinia guttata"),
    X("mulberry", "mulberry-moth", "Tut parvonasi", "Тутовая огнёвка", "Mulberry pyralid", "Glyphodes pyloalis",
      "Qurtlar barglarni yeydi va o'rgimchak to'riga o'xshash to'r o'raydi; barglar ipak qurtini boqish uchun "
      "yaroqsiz bo'lib qoladi.",
      "Glyphodes pyloalis kapalagi; mavsumda bir necha avlod beradi, to'kilgan barglar va po'stloq yoriqlarida "
      "qishlaydi.",
      "May–oktabr.", ["sanitation", "trapping_bands", "beneficial_insects", "inspect_regularly"], kind="pest",
      risk="high"),
    # lemon
    H("lemon"),
    D("lemon", "scale-insects"),
    D("lemon", "spider-mite"),
    X("lemon", "gummosis", "Gommoz (fitoftoroz)", "Гоммоз цитрусовых", "Citrus gummosis", "Phytophthora citrophthora",
      "Tana asosida po'stloq yoriladi va undan yelim oqadi, ostidagi yog'och qo'ng'irlashadi; barglar sarg'ayib "
      "to'kiladi.",
      "Phytophthora turlari; ortiqcha sug'orish, chuqur o'tqazish va suv to'planishi.",
      "Butun mavsum.", ["proper_irrigation", "pruning_wounds", "sanitation"]),
    # walnut
    H("walnut"),
    D("walnut", "bacterial-blight", "Xanthomonas arboricola pv. juglandis", name_uz="Yong'oq bakteriozi",
      symptoms="Barg, yosh novda va mevalarda qora dog'lar; mevalar qorayadi, ichi chiriydi va muddatidan oldin "
               "to'kiladi."),
    D("walnut", "anthracnose", "Ophiognomonia leptostyla", name_uz="Antraknoz (qo'ng'ir dog'lanish)"),
    D("walnut", "codling-moth", name_uz="Olma qurti (yong'oqda)"),
    # almond
    H("almond"),
    D("almond", "shot-hole"),
    D("almond", "monilia", "Monilinia laxa"),
    X("almond", "seed-wasp", "Bodom urug'xo'ri", "Миндальный семяед", "Almond seed wasp", "Eurytoma amygdali",
      "Lichinkalar urug' (mag'iz) ichini yeydi; zararlangan mevalar burishib, qishda ham shoxda osilib qoladi.",
      "Eurytoma amygdali; shoxda qolgan mevalar ichida qishlaydi.",
      "Aprel–may (uchish davri).", ["collect_fallen_fruit", "pruning_sanitation", "deep_plowing"], kind="pest",
      risk="high"),
    # pistachio
    H("pistachio"),
    D("pistachio", "leaf-spot", "Septoria pistaciarum", name_uz="Septorioz", name_ru="Септориоз"),
    X("pistachio", "psylla", "Pista bargburgasi", "Фисташковая листоблошка", "Pistachio psylla", "Agonoscena pistaciae",
      "Barglarda ko'p miqdorda yopishqoq shira va qora mog'or; barglar sarg'ayib to'kiladi, hosil kamayadi.",
      "Agonoscena pistaciae; mavsumda bir necha avlod beradi.",
      "Bahor–yoz.", ["beneficial_insects", "inspect_regularly", "nitrogen_balance"], kind="pest"),
    # strawberry
    H("strawberry"),
    D("strawberry", "gray-mold"),
    D("strawberry", "leaf-spot", "Mycosphaerella fragariae", name_uz="Oq dog'lanish (ramulyarioz)"),
    D("strawberry", "powdery-mildew", "Podosphaera aphanis"),
    X("strawberry", "strawberry-mite", "Qulupnay kanasi", "Земляничный клещ", "Strawberry mite", "Phytonemus pallidus",
      "Yosh barglar burishib, sarg'ish-moysimon tus oladi va o'sishdan qoladi; rezavorlar mayda bo'ladi.",
      "Phytonemus pallidus; barg qo'ltiqlarida qishlaydi, ko'chat orqali tarqaladi.",
      "Bahor–yoz.", ["healthy_seedlings", "sanitation", "inspect_regularly"], kind="pest"),
    # raspberry
    H("raspberry"),
    D("raspberry", "anthracnose", "Elsinoe veneta"),
    D("raspberry", "gray-mold"),
    X("raspberry", "raspberry-beetle", "Malina qo'ng'izi", "Малинный жук", "Raspberry beetle", "Byturus tomentosus",
      "Qo'ng'izlar g'uncha va gullarni yeydi, lichinkalar rezavor ichida bo'ladi; rezavorlar mayda, qurtli va "
      "chiriydi.",
      "Byturus tomentosus; tuproqda qishlaydi.",
      "May–iyun.", ["deep_plowing", "hand_picking", "inspect_regularly"], kind="pest"),
]

# ---------------------------------------------------------------- more problems for the pilot crops in data.py
DISEASES_FOR_PILOT_CROPS = [
    D("tomato", "whitefly", similar=["tomato-yellow-leaf-curl-virus"]),
    D("tomato", "gray-mold"),
    D("potato", "colorado-beetle"),
    X("potato", "common-scab", "Oddiy qo'tir", "Обыкновенная парша картофеля", "Common scab", "Streptomyces scabies",
      "Tuganak yuzasida qo'ng'ir, g'adir-budur po'kaksimon yaralar; tuganak tovarlik sifatini yo'qotadi.",
      "Streptomyces bakteriyalari; quruq, ishqoriy va yangi go'ng solingan tuproqda kuchayadi.",
      "Tuganak hosil bo'lish davri.", ["proper_irrigation", "rotation", "certified_seed"]),
    X("potato", "virus-y", "Y virusi (PVY)", "Y-вирус картофеля", "Potato virus Y", "Potato virus Y",
      "Barglarda mozaika, burishish va tomirlar nekrozi; pastki barglar quriydi, lekin poyaga osilib qoladi; hosil "
      "kamayadi.",
      "Potyvirus; shiralar va kasallangan urug'lik tuganak orqali tarqaladi.",
      "Butun mavsum.", ["certified_seed", "remove_infected_plants", "weed_control"], kind="virus"),
    D("apple", "powdery-mildew", "Podosphaera leucotricha"),
    D("apple", "codling-moth"),
    D("apple", "fire-blight"),
    D("grape", "spider-mite"),
    X("grape", "berry-moth", "Uzum bargo'rari", "Гроздевая листовёртка", "European grapevine moth", "Lobesia botrana",
      "Qurtlar g'uncha va g'ujumlarni yeydi va ularni to'r bilan o'raydi; zararlangan g'ujumlar chiriydi.",
      "Lobesia botrana kapalagi; po'stloq ostida g'umbak holida qishlaydi, mavsumda 2–3 avlod.",
      "May–avgust.", ["pheromone_monitoring", "pruning_sanitation", "beneficial_insects"], kind="pest", risk="high"),
    D("grape", "gray-mold"),
    D("cucumber", "aphids", "Aphis gossypii", name_uz="Poliz shirasi"),
    D("cucumber", "whitefly"),
    D("cucumber", "bacterial-blight", "Pseudomonas syringae pv. lachrymans", name_uz="Burchakli dog'lanish (bakterioz)"),
    D("wheat", "smut", "Ustilago tritici", name_uz="Chang qorakuya"),
    X("wheat", "sunn-pest", "Zararli xasva", "Вредная черепашка", "Sunn pest", "Eurygaster integriceps",
      "Bahorda qandalalar poya va barglarni so'radi, poyalar oqarib quriydi; keyin donni so'rib, unning non "
      "yopishga yaroqliligini keskin yomonlashtiradi.",
      "Eurygaster integriceps; tog'oldi hududlarda o'simlik qoldiqlari ostida qishlaydi va bahorda dalaga uchib keladi.",
      "Aprel–iyun.", ["harvest_timely", "beneficial_insects", "inspect_regularly"], kind="pest", risk="high"),
    D("wheat", "aphids", "Diuraphis noxia, Schizaphis graminum", name_uz="G'alla shirasi"),
]
