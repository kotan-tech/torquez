"""What every clickable part is and how it works — in detail and in plain words.

Each entry: part id -> {"tr": (title, detailed, plain), "en": (title, detailed, plain)}.
"""
from __future__ import annotations

from .i18n import knowledge_entry, lang

K: dict[str, dict[str, tuple[str, str, str]]] = {}


def _k(pid: str, tr: tuple[str, str, str], en: tuple[str, str, str]) -> None:
    K[pid] = {"tr": tr, "en": en}


# ======================================================================= ENGINE
_k("block",
   ("Motor bloğu",
    "Dökme demir ya da alüminyumdan dökülen gövde. Silindirleri, su ceplerini, yağ kanallarını ve krank "
    "yataklarını taşır. Yanma basıncının her çevrimde oluşturduğu tonlarca kuvveti silindir kapağı "
    "civatalarından ana yataklara aktarır; bu yüzden rijitliği, motorun ne kadar yüksek basınca "
    "dayanabileceğini belirler.",
    "Motorun iskeleti. Bütün hareketli parçalar onun içinde ya da üstünde durur."),
   ("Engine block",
    "The cast-iron or aluminium casting that carries the cylinders, coolant passages, oil galleries and "
    "main bearings. Every combustion event pulls the head studs against the main bearings with several "
    "tonnes of force, so the block's stiffness limits how much cylinder pressure the engine can take.",
    "The engine's skeleton: everything else is mounted in or on it."))
_k("cylinder",
   ("Silindir (gömlek)",
    "Pistonun içinde gidip geldiği honlanmış boru. Çapı (bore) ile pistonun yolu (strok) çarpımı tek "
    "silindirin süpürme hacmini verir: Vd = π/4 · çap² · strok. Duvardaki çapraz hon çizgileri yağı tutar, "
    "segmanlar bu yağ filminin üzerinde kayar.",
    "Pistonun içinde yukarı aşağı gittiği boru. Ne kadar genişse motor o kadar çok hava alır."),
   ("Cylinder (liner)",
    "The honed bore the piston runs in. Bore times stroke gives the swept volume of one cylinder: "
    "Vd = π/4 · bore² · stroke. The cross-hatch on the wall holds oil, and the rings ride on that film.",
    "The tube the piston slides up and down in. The wider it is, the more air the engine breathes."))
_k("piston",
   ("Piston",
    "Yanma basıncını kuvvete çeviren alüminyum parça: F = p · A. 86 mm çaplı bir pistonda 70 bar "
    "basınç yaklaşık 40 kN, yani 4 tonluk bir kuvvet demektir. Piston saniyede yüzlerce kez durup ters "
    "yöne hızlanır; ivmesi devrin karesiyle büyür, bu yüzden hafif piston yüksek devrin anahtarıdır.",
    "Yanan gazın ittiği tıpa. İtilince aşağı iner ve bu hareket krankı çevirir."),
   ("Piston",
    "The aluminium plug that turns gas pressure into force: F = p · A. On an 86 mm piston, 70 bar is about "
    "40 kN — four tonnes. It stops and reverses hundreds of times a second; its acceleration grows with the "
    "square of rpm, so a light piston is the key to revving high.",
    "The plug the burning gas pushes on. Its downward push turns the crank."))
_k("rings",
   ("Segmanlar",
    "Pistonun üzerindeki üç halka. Üst kompresyon segmanı yanma gazını tutar, ikincisi kalan sızıntıyı "
    "keser ve yağı aşağı sıyırır, alttaki yağ segmanı silindir duvarındaki fazla yağı kartere geri yollar. "
    "Segmanlardan sızan gaza 'blow-by' denir.",
    "Pistonun etrafındaki halkalar; gazın aşağı, yağın yukarı kaçmasını engeller."),
   ("Piston rings",
    "Three rings on the piston. The top compression ring seals combustion gas, the second stops what "
    "slips past and scrapes oil down, and the bottom oil-control ring returns surplus oil to the sump. "
    "Gas that leaks past them is called blow-by.",
    "Rings around the piston that keep gas from leaking down and oil from creeping up."))
_k("wrist_pin",
   ("Piston pimi",
    "Pistonu biyele bağlayan sertleştirilmiş çelik pim. Biyel bu pim etrafında ileri geri salınır; pim "
    "hem yanma kuvvetini hem de pistonun atalet kuvvetini taşır.",
    "Pistonu biyele bağlayan kısa mil."),
   ("Wrist (gudgeon) pin",
    "The hardened steel pin that joins piston and rod. The rod swings around it, and it carries both the "
    "gas force and the piston's inertia force.",
    "The short pin that joins the piston to the connecting rod."))
_k("conrod",
   ("Biyel kolu",
    "Pistonun doğrusal hareketini krankın dönme hareketine çeviren çubuk. Biyel boyunun krank yarıçapına "
    "oranı (l/r) önemlidir: kısa biyel pistonu ÜÖN çevresinde daha hızlı hareket ettirir, yan kuvveti ve "
    "ikinci derece titreşimi büyütür. Uzun biyel daha yumuşaktır ama motoru uzatır.",
    "Pistonu krank miline bağlayan kol. İleri geri hareketi dönmeye çevirir."),
   ("Connecting rod",
    "Converts the piston's straight motion into rotation. The ratio of rod length to crank radius (l/r) "
    "matters: a short rod moves the piston faster around TDC and raises side load and second-order "
    "vibration; a long rod is smoother but makes the engine taller.",
    "The arm that links the piston to the crankshaft, turning up-and-down into round-and-round."))
_k("crankshaft",
   ("Krank mili",
    "Motorun çıkış mili. Her silindirin biyeli kendi muylusuna bağlanır; muylular arasındaki açılar "
    "ateşleme sırasını ve motorun dengesini belirler. Krank yarıçapı stroğun yarısıdır. Krankın üzerindeki "
    "tork, silindirlerin anlık torklarının toplamıdır — bu toplam düzgün değildir, dalgalanır.",
    "Pistonların ittiği, dönen ana mil. Arabanın tekerleklerine giden hareket buradan başlar."),
   ("Crankshaft",
    "The engine's output shaft. Each rod runs on its own crankpin; the angles between pins set the firing "
    "order and the engine's balance. The crank radius is half the stroke. Torque on the crank is the sum of "
    "every cylinder's instantaneous torque — and that sum pulses rather than staying smooth.",
    "The main rotating shaft the pistons push around. The car's motion starts here."))
_k("counterweight",
   ("Karşı ağırlık",
    "Krank kollarının karşı tarafındaki kütleler. Dönen kütleleri ve pistonun birinci derece atalet "
    "kuvvetinin bir kısmını dengeler. İkinci derece kuvvetleri dengeleyemez; sıralı dörtlerde bunun için "
    "iki kat hızla dönen balans milleri kullanılır.",
    "Krankı dengede tutan ağırlıklar; motorun sallanmasını azaltır."),
   ("Counterweight",
    "Masses opposite the crank throws. They balance the rotating masses and part of the piston's first-order "
    "inertia force. They cannot cancel second-order forces; inline fours use balance shafts spinning at twice "
    "crank speed for that.",
    "Weights on the crank that keep it from shaking the engine."))
_k("flywheel",
   ("Volan",
    "Krankın ucundaki ağır disk. Ateşlemeler arasındaki tork dalgalanmasını ataletiyle yumuşatır ve "
    "debriyajın sürtünme yüzeyini taşır. Hafif volan motorun daha çabuk devirlenmesini sağlar ama "
    "rölantiyi ve kalkışı zorlaştırır.",
    "Motorun düzgün dönmesine yardım eden ağır tekerlek."),
   ("Flywheel",
    "The heavy disc on the end of the crank. Its inertia smooths the torque pulses between firings, and it "
    "carries the clutch friction face. A light flywheel lets the engine rev up faster but makes idle and "
    "pulling away harder.",
    "A heavy wheel that keeps the engine spinning smoothly."))
_k("head",
   ("Silindir kapağı",
    "Yanma odasının tavanı. Supapları, supap yaylarını, eksantrik millerini, bujiyi ve emme-egzoz "
    "kanallarını taşır. Kanalların şekli havanın silindire ne kadar kolay dolduğunu ve içeride nasıl "
    "döndüğünü (tumble/swirl) belirler.",
    "Motorun üst kapağı; supaplar ve buji burada."),
   ("Cylinder head",
    "The roof of the combustion chamber. It carries the valves, springs, camshafts, spark plug and the "
    "intake and exhaust ports. Port shape decides how easily air flows in and how it tumbles or swirls "
    "inside the cylinder.",
    "The lid on top of the engine; valves and spark plug live here."))
_k("camshaft_in",
   ("Emme eksantrik mili",
    "Krankın yarı hızında döner (iki krank turunda bir tur). Üzerindeki kamların profili emme supabının "
    "ne zaman açılıp kapanacağını ve ne kadar kalkacağını belirler. Uzun süreli (geniş) kam yüksek devirde "
    "doldurmayı artırır, düşük devirde torku düşürür.",
    "Supapları doğru anda açan, yumurta biçimli çıkıntıları olan mil."),
   ("Intake camshaft",
    "Turns at half crank speed — one turn per two crank revolutions. The cam lobe profile sets when the "
    "intake valve opens and closes and how far it lifts. A long-duration cam fills the cylinder better at "
    "high rpm and loses torque low down.",
    "A shaft with egg-shaped lobes that opens the valves at the right moment."))
_k("camshaft_ex",
   ("Egzoz eksantrik mili",
    "Egzoz supabını açar. Egzozun güç stroku bitmeden, AÖN'den önce açılması (EVO) basıncın çoğunu "
    "pistonu itmeden dışarı salar ama egzoz strokunda pistonun gaza karşı çalışmasını azaltır.",
    "Egzoz supabını açıp kapatan mil."),
   ("Exhaust camshaft",
    "Opens the exhaust valve. Opening before BDC (EVO) throws away some pressure that could still push the "
    "piston, but saves the piston from fighting the gas on the exhaust stroke.",
    "The shaft that opens and shuts the exhaust valve."))
_k("intake_valve",
   ("Emme supabı",
    "Taze hava-yakıt karışımını içeri alan kapı. Emme kapanma açısı (IVC) çok önemlidir: geç kapanırsa "
    "yüksek devirde gazın ataletiyle daha fazla hava dolar, düşük devirde ise piston karışımın bir kısmını "
    "geri iter.",
    "Havanın silindire girdiği kapı."),
   ("Intake valve",
    "The door that lets the fresh charge in. Intake closing (IVC) matters most: closing late uses the gas "
    "column's momentum to pack in more air at high rpm, but at low rpm the rising piston pushes some charge "
    "back out.",
    "The door air comes in through."))
_k("exhaust_valve",
   ("Egzoz supabı",
    "Yanmış gazları dışarı bırakır. Egzoz gazı 800–1000 °C'dir; bu yüzden egzoz supabı emmeden küçük "
    "olsa da ısıya dayanıklı alaşımdan yapılır, bazen içi sodyumla doldurulur.",
    "Yanmış gazın dışarı çıktığı kapı."),
   ("Exhaust valve",
    "Lets the burnt gas out. Exhaust gas is 800–1000 °C, so the exhaust valve, though smaller than the intake, "
    "is made of heat-resistant alloy and is sometimes sodium-filled.",
    "The door burnt gas leaves through."))
_k("valve_spring",
   ("Supap yayı",
    "Supabı kama göre kapatan yay. Yüksek devirde kam supabı öyle hızlı açar ki yay yetişemezse supap "
    "kamdan ayrılır ('valve float') ve pistona çarpabilir. Kırmızı çizgiyi çoğu zaman bu belirler.",
    "Supabı geri kapatan yay."),
   ("Valve spring",
    "Closes the valve behind the cam. At high rpm the cam throws the valve so hard that a weak spring lets it "
    "leave the lobe (valve float), and it may hit the piston. This often sets the redline.",
    "The spring that snaps the valve shut again."))
_k("intake_port",
   ("Emme kanalı ve manifoldu",
    "Gaz kelebeğinden supaba giden yol. Kanal boyu bir organ borusu gibi çalışır: kapanan supaptan "
    "yansıyan basınç dalgası doğru devirde tekrar supaba vardığında silindire fazladan hava iter. Uzun "
    "kanal bu etkiyi düşük devre, kısa kanal yüksek devre taşır.",
    "Havanın motora giderken geçtiği borular."),
   ("Intake runner & manifold",
    "The path from throttle to valve. Runner length works like an organ pipe: the pressure wave reflected from "
    "the closing valve arrives back at the right rpm and pushes extra air in. Long runners tune low rpm, short "
    "runners high rpm.",
    "The pipes air travels through on its way into the engine."))
_k("exhaust_port",
   ("Egzoz kanalı",
    "Yanmış gazın silindir kapağından çıktığı kanal ve manifold. Egzoz açılır açılmaz yüksek basınçlı gaz "
    "patlar gibi çıkar ('blowdown'); turbo bu enerjiyi kullanır.",
    "Egzoz gazının motordan çıktığı yol."),
   ("Exhaust port",
    "The passage and manifold the burnt gas leaves by. The moment the valve opens, high-pressure gas rushes "
    "out (blowdown); a turbocharger harvests that energy.",
    "The way exhaust gas leaves the engine."))
_k("spark_plug",
   ("Buji",
    "Sıkıştırma strokunun sonunda, ÜÖN'den birkaç derece önce kıvılcım çakar (ateşleme avansı). Alev "
    "cephesinin yanmayı bitirmesi 40–60 krank derecesi sürer; avans, basınç tepesinin ÜÖN'den yaklaşık "
    "15° sonra oluşacağı şekilde ayarlanır. Fazla avans vuruntu yapar, az avans güç kaybettirir.",
    "Karışımı tutuşturan kıvılcımı çakar."),
   ("Spark plug",
    "Fires a few degrees before TDC at the end of compression (ignition advance). The flame takes 40–60 crank "
    "degrees to burn through, so advance is set so that peak pressure lands about 15° after TDC. Too much "
    "advance knocks; too little wastes power.",
    "Makes the spark that lights the mixture."))
_k("injector",
   ("Enjektör",
    "Dizelde yakıtı 1500–2500 bar basınçla doğrudan sıcak sıkıştırılmış havaya püskürtür; yakıt kendi "
    "kendine tutuşur. Gücü gaz kelebeği değil püskürtülen yakıt miktarı belirler.",
    "Yakıtı silindirin içine püskürten meme."),
   ("Injector",
    "In a diesel it sprays fuel at 1500–2500 bar straight into the hot compressed air, where it ignites by "
    "itself. Power is set by how much fuel is injected, not by a throttle.",
    "The nozzle that sprays fuel into the cylinder."))
_k("chamber",
   ("Yanma odası",
    "Piston ÜÖN'deyken kalan küçük hacim (Vc). Sıkıştırma oranı ε = (Vd + Vc) / Vc. Oran büyüdükçe "
    "teorik verim artar (η = 1 − ε^(1−γ)), ama karışım fazla ısınır ve benzinde vuruntu başlar.",
    "Karışımın yandığı, pistonun üstündeki küçük boşluk."),
   ("Combustion chamber",
    "The small volume left at TDC (Vc). Compression ratio ε = (Vd + Vc) / Vc. A higher ratio raises the ideal "
    "efficiency (η = 1 − ε^(1−γ)) but heats the charge until petrol starts to knock.",
    "The small space above the piston where the mixture burns."))
_k("water_jacket",
   ("Su ceketi",
    "Silindirlerin çevresindeki soğutma suyu kanalları. Yakıt enerjisinin yaklaşık üçte biri duvarlardan "
    "soğutma suyuna geçer ve radyatörden atılır.",
    "Motoru serin tutan su kanalları."),
   ("Water jacket",
    "Coolant passages around the cylinders. Roughly a third of the fuel's energy goes through the walls into "
    "the coolant and out through the radiator.",
    "Coolant channels that keep the engine from overheating."))
_k("sump",
   ("Karter ve yağ",
    "Motorun altındaki yağ haznesi. Yağ pompası yağı yataklara basar; krank, biyel ve kam yatakları "
    "metal-metal temas etmeden ince bir yağ filmi üzerinde döner.",
    "Motor yağının toplandığı kap."),
   ("Sump & oil",
    "The oil reservoir under the engine. The pump feeds the bearings; crank, rod and cam bearings run on a thin "
    "oil film without metal-to-metal contact.",
    "The pan where the engine oil collects."))
_k("timing",
   ("Triger kayışı / zinciri",
    "Krankı eksantrik millerine 2:1 oranında bağlar. Krank iki tur atarken kam bir tur atar, çünkü dört "
    "zamanlı çevrim 720° sürer ve her supap bu sürede bir kez açılır.",
    "Krankı eksantriklere bağlayan kayış; supapların zamanlamasını tutar."),
   ("Timing belt / chain",
    "Drives the camshafts from the crank at 2:1. The cam turns once while the crank turns twice, because the "
    "four-stroke cycle lasts 720° and each valve opens once in that time.",
    "The belt linking crank and cams so the valves stay in time."))
_k("throttle",
   ("Gaz kelebeği",
    "Benzinli motorda gücü emme manifoldundaki basıncı düşürerek ayarlar. Yarım gazda piston kısmi "
    "vakuma karşı hava çeker — bu 'pompalama kaybı' benzinli motorların düşük yükte verimsiz olmasının "
    "ana nedenidir.",
    "Gaz pedalına bağlı kapak; motora ne kadar hava gireceğini belirler."),
   ("Throttle",
    "In a petrol engine it controls power by lowering manifold pressure. At part throttle the piston sucks "
    "against a partial vacuum — this pumping loss is the main reason petrol engines are inefficient at light load.",
    "The flap linked to the accelerator; it decides how much air gets in."))
_k("turbo",
   ("Turbo",
    "Egzoz gazıyla dönen bir türbin aynı mil üzerindeki kompresörü çevirir ve havayı sıkıştırır. Daha "
    "yoğun hava = daha çok yakıt = daha çok güç. Türbin ancak yeterli egzoz akışında hızlanır; düşük devirdeki "
    "bu gecikmeye 'turbo lag' denir.",
    "Egzozun çevirdiği, motora fazladan hava basan pervane."),
   ("Turbocharger",
    "An exhaust-driven turbine spins a compressor on the same shaft and squeezes the intake air. Denser air means "
    "more fuel and more power. The turbine only spins up with enough exhaust flow; that low-rpm delay is turbo lag.",
    "An exhaust-driven fan that blows extra air into the engine."))
_k("intercooler",
   ("Ara soğutucu",
    "Kompresör havayı sıkıştırırken ısıtır. Ara soğutucu bu havayı yeniden soğutur: soğuk hava daha yoğundur "
    "ve vuruntu riskini düşürür.",
    "Turbonun ısıttığı havayı soğutan radyatör."),
   ("Intercooler",
    "Compressing air heats it. The intercooler cools it again: cold air is denser and less prone to knock.",
    "A radiator that cools the air the turbo has heated."))
_k("tdc",
   ("ÜÖN ve AÖN",
    "Üst ölü nokta (ÜÖN) pistonun en yukarıda durduğu, alt ölü nokta (AÖN) en aşağıda durduğu andır. "
    "Bu anlarda piston hızı sıfırdır. Bütün supap ve ateşleme zamanlamaları bu noktalara göre derece "
    "olarak verilir.",
    "Pistonun en üstte ve en altta durduğu anlar."),
   ("TDC and BDC",
    "Top dead centre (TDC) is where the piston is highest, bottom dead centre (BDC) where it is lowest. Piston "
    "speed is zero there. All valve and ignition timings are given in degrees from these points.",
    "The moments the piston is at the very top and very bottom."))
_k("pv",
   ("P–V diyagramı",
    "Silindir basıncının hacme göre grafiği. Üst döngünün içindeki alan bir çevrimde gazın pistona "
    "yaptığı işi, alttaki küçük döngü emme ve egzozda harcanan pompalama işini gösterir. Ortalama "
    "basınç (IMEP) bu işin süpürme hacmine bölümüdür; tork doğrudan bununla orantılıdır.",
    "Motorun bir turda ne kadar iş yaptığını gösteren grafik: döngü ne kadar büyükse o kadar güç."),
   ("P–V diagram",
    "Cylinder pressure against volume. The area inside the upper loop is the work the gas does on the piston "
    "each cycle; the small lower loop is the pumping work spent breathing. Mean pressure (IMEP) is that work "
    "divided by swept volume, and torque is directly proportional to it.",
    "A plot of how much work the engine does per cycle: the bigger the loop, the more power."))
_k("knock",
   ("Vuruntu",
    "Alev cephesi gelmeden önce yanmamış karışımın kendi kendine patlamasıdır. Basınç dalgaları pistonu "
    "döver, segman ve piston tepesini eritebilir. Yüksek oktan, düşük sıkıştırma, az avans ve soğuk hava "
    "vuruntuyu önler. torquez tepe basıncı yakıtın sınırıyla karşılaştırır; 1'in üstü tehlikelidir.",
    "Yakıtın zamansız patlaması; motora zarar verir."),
   ("Knock",
    "Unburnt mixture exploding by itself before the flame reaches it. Pressure waves hammer the piston and can "
    "melt rings and crowns. High octane, lower compression, less advance and cold air prevent it. torquez "
    "compares peak pressure with the fuel's limit; above 1 is dangerous.",
    "Fuel going off too early — it damages the engine."))
_k("firing",
   ("Ateşleme sırası",
    "Silindirlerin hangi sırayla ateşlendiği. Sıralı dörtte 1-3-4-2: her 180° krank dönüşünde bir "
    "ateşleme olur. Sıra, krankın eğilmesini ve titreşimi dağıtacak şekilde seçilir.",
    "Silindirlerin sırayla patlama düzeni."),
   ("Firing order",
    "The order the cylinders fire in. On an inline four it is 1-3-4-2: one firing every 180° of crank. The "
    "order is chosen to spread crank bending and vibration.",
    "The sequence in which the cylinders fire."))
_k("balance",
   ("Motor dengesi",
    "Pistonların ileri geri hareketi serbest kuvvetler üretir. Birinci derece kuvvet krank hızında, ikinci "
    "derece kuvvet iki kat hızda titreşir. Sıralı altı ve boxer altı kendi kendine dengelidir; sıralı "
    "dört ikinci derece kuvvet üretir, çapraz düzlemli V8 birinci derece bir çift (moment) üretir ve karşı "
    "ağırlıklarla dengelenir. Değerler karşı ağırlıklar ve balans milleri hesaba katılmadan verilir.",
    "Motorun ne kadar sallanacağı; bazı silindir düzenleri doğal olarak daha pürüzsüzdür."),
   ("Engine balance",
    "Reciprocating pistons create free forces. First-order forces shake at crank speed, second-order at twice "
    "that. Inline sixes and flat sixes balance themselves; inline fours leave a second-order force, and cross-"
    "plane V8s leave a first-order couple that counterweights cancel. Figures are before counterweights and "
    "balance shafts.",
    "How much the engine wants to shake — some layouts are naturally smoother."))
_k("curve",
   ("Tork ve güç eğrisi",
    "Tam gazda her devirdeki tork ve güç. Güç = tork × açısal hız (P = T·ω), bu yüzden tork düşmeye "
    "başladıktan sonra bile güç bir süre artar. Tork eğrisinin şeklini çoğunlukla dolum verimi (VE) belirler.",
    "Motorun her devirde ne kadar ittiğini (tork) ve ne kadar iş yaptığını (güç) gösterir."),
   ("Torque & power curve",
    "Torque and power at full throttle across the rev range. Power = torque × angular speed (P = T·ω), so power "
    "keeps rising for a while after torque starts to fall. The shape of the torque curve mostly follows "
    "volumetric efficiency.",
    "How hard the engine pushes (torque) and how much work it does (power) at each rpm."))
_k("crank_torque",
   ("Anlık krank torku",
    "Her silindirin gaz ve atalet kuvvetlerinden doğan torkun krank açısına göre toplamı. Az silindirde "
    "tork negatife bile düşer (sıkıştırma ve atalet); silindir sayısı arttıkça eğri düzleşir. Ortalaması "
    "motorun ürettiği net torktur.",
    "Krankın her an ne kadar zorlandığı; az silindirde sarsıntılı, çok silindirde pürüzsüz."),
   ("Instantaneous crank torque",
    "The sum over crank angle of every cylinder's torque from gas and inertia forces. With few cylinders it even "
    "goes negative (compression and inertia); more cylinders flatten it. Its average is the engine's net torque.",
    "How hard the crank is being pushed at each instant — lumpy with few cylinders, smooth with many."))
_k("ve",
   ("Dolum (volumetrik) verimi",
    "Silindire giren havanın, süpürme hacmini manifold yoğunluğunda doldurabilecek havaya oranı. Kanal "
    "boyu ve kam süresi bunu belirli bir devirde zirveye çıkarır; çok yüksek devirde supaplardan geçen "
    "hava ses hızına yaklaşır (Mach indeksi) ve verim hızla düşer.",
    "Motorun her turda ne kadar dolu nefes alabildiği."),
   ("Volumetric efficiency",
    "Air actually trapped compared with filling the swept volume at manifold density. Runner length and cam "
    "duration make it peak at one rpm; at very high rpm the flow through the valves nears the speed of sound "
    "(Mach index) and it drops fast.",
    "How full a breath the engine takes on each cycle."))

# ======================================================================= TRANSMISSION
_k("clutch_disc",
   ("Debriyaj balatası",
    "Volan ile baskı plakası arasına sıkışan sürtünme diski. Taşıyabileceği tork T = μ · F · r_eff · n "
    "(sürtünme katsayısı × baskı kuvveti × etkin yarıçap × yüzey sayısı). Motor torku bunu aşarsa debriyaj kaçırır.",
    "Motoru tekerleklere bağlayıp ayıran sürtünme diski."),
   ("Clutch disc",
    "The friction disc clamped between flywheel and pressure plate. The torque it can carry is "
    "T = μ · F · r_eff · n (friction × clamp load × effective radius × faces). If engine torque exceeds that, it slips.",
    "The friction disc that connects and disconnects the engine from the wheels."))
_k("pressure_plate",
   ("Baskı plakası",
    "Diyafram yayıyla balatayı volana bastırır. Pedala basınca rulman diyaframın ortasını iter, baskı "
    "kalkar ve motor şanzımandan ayrılır.",
    "Balatayı volana bastıran yaylı kapak."),
   ("Pressure plate",
    "Its diaphragm spring clamps the disc to the flywheel. Pressing the pedal pushes the release bearing into the "
    "diaphragm's centre, the clamp lifts and the engine is disconnected.",
    "The spring-loaded cover that squeezes the disc against the flywheel."))
_k("release_bearing",
   ("Debriyaj rulmanı",
    "Pedal hareketini dönen diyafram yayına aktaran rulman.",
    "Pedala basınca baskıyı kaldıran rulman."),
   ("Release bearing",
    "Passes the pedal's push to the spinning diaphragm spring.",
    "The bearing that lifts the clamp when you press the pedal."))
_k("input_shaft",
   ("Giriş mili",
    "Debriyaj balatasından gelen torku şanzımana sokar. Motor devrinde döner.",
    "Motorun dönüşünü şanzımana getiren mil."),
   ("Input shaft",
    "Brings torque from the clutch disc into the gearbox. Turns at engine speed.",
    "The shaft that carries engine rotation into the gearbox."))
_k("countershaft",
   ("Ara mil",
    "Giriş milinden sabit bir dişli çiftiyle tahrik edilir ve her vitesin sabit dişlisini taşır. Tüm "
    "dişliler sürekli kavrama hâlindedir; vites seçmek yalnızca hangi dişlinin çıkış miline kilitleneceğini seçer.",
    "Bütün vites dişlilerini taşıyan ve sürekli dönen mil."),
   ("Countershaft (layshaft)",
    "Driven from the input shaft by a constant-mesh pair, it carries the fixed gear for every ratio. All gears are "
    "always in mesh; selecting a gear only chooses which one is locked to the output shaft.",
    "The always-turning shaft that carries all the gear wheels."))
_k("output_shaft",
   ("Çıkış mili",
    "Üzerindeki vites dişlileri boşta döner; senkromeç kovanı hangisini mile kilitlerse tork o dişliden "
    "geçer. Çıkış milinin devri = motor devri ÷ vites oranı.",
    "Tekerleklere giden dönüşün şanzımandan çıktığı mil."),
   ("Output shaft",
    "Its gears freewheel until a synchro sleeve locks one to the shaft; torque then flows through that pair. "
    "Output speed = engine speed ÷ gear ratio.",
    "The shaft where rotation leaves the gearbox for the wheels."))
_k("gear_pair",
   ("Vites dişli çifti",
    "Oran = büyük dişli diş sayısı ÷ küçük dişli diş sayısı. 1. viteste küçük dişli büyüğü çevirir: devir "
    "düşer, tork aynı oranda artar. Helis dişliler sessiz çalışır ama eksenel kuvvet üretir.",
    "Biri büyük biri küçük iki dişli; hızı torka ya da torku hıza çevirir."),
   ("Gear pair",
    "Ratio = teeth on the driven gear ÷ teeth on the driving gear. In first, a small gear turns a big one: speed "
    "falls and torque rises by the same factor. Helical teeth run quietly but create axial thrust.",
    "A small and a big gear that trade speed for torque or the other way round."))
_k("synchro",
   ("Senkromeç",
    "Vites takılmadan önce konik sürtünme halkası dişlinin hızını mil hızına eşitler; ancak hızlar eşit "
    "olunca kovan köpek dişlerine kayar. Eskiden bunun yerine 'çift debriyaj' yapılırdı.",
    "Vitesi takmadan önce dişlilerin hızını eşitleyen halka; vitesin 'gıcırdamadan' geçmesini sağlar."),
   ("Synchromesh",
    "Before the gear engages, a cone friction ring brings the gear to shaft speed; only then does the sleeve slide "
    "over the dog teeth. Drivers used to double-declutch to do this by hand.",
    "A ring that matches gear speeds before engagement so the shift does not grind."))
_k("selector",
   ("Vites çatalı",
    "Vites kolunun hareketini senkromeç kovanına aktaran çatal. Her çatal iki vitese hizmet eder.",
    "Vites kolunun ittiği, kovanı kaydıran çatal."),
   ("Selector fork",
    "Carries the gear lever's movement to the synchro sleeve. Each fork serves two gears.",
    "The fork the gear lever moves to slide the sleeve."))
_k("converter",
   ("Tork konvertörü",
    "Otomatik şanzımanda debriyajın yerini alan sıvı kaplin. Pompa yağı türbine atar; arada duran stator "
    "yağın yönünü çevirerek düşük hızda torku 2 kata kadar artırır. Kilitlenme devrinde (stall) motor "
    "araç dururken bile bu devre çıkabilir.",
    "Otomatik vitesteki yağla çalışan debriyaj."),
   ("Torque converter",
    "The fluid coupling that replaces the clutch in an automatic. The pump throws oil at the turbine; the stator "
    "between them turns the flow and multiplies torque up to about 2× at low speed. At stall rpm the engine can "
    "run that fast even with the car held still.",
    "The oil-filled clutch of an automatic gearbox."))
_k("dct",
   ("Çift kavramalı şanzıman",
    "Biri tek, biri çift vitesler için iki debriyaj. Sonraki vites önceden takılı bekler; değişim bir "
    "debriyaj açılırken diğeri kapanarak, çekiş kesilmeden yapılır.",
    "İki debriyajlı, vitesi kesintisiz değiştiren şanzıman."),
   ("Dual-clutch gearbox",
    "Two clutches, one for odd and one for even gears. The next gear is pre-selected; the shift is one clutch "
    "opening while the other closes, without cutting drive.",
    "A two-clutch gearbox that shifts without a gap in drive."))
_k("gearchart",
   ("Vites–hız diyagramı",
    "Her vitesin devir–hız doğrusu. Vites değiştirince devir aşağı düşer; düşüşün ne kadar olduğu oranlar "
    "arasındaki adıma bağlıdır. İyi bir kademelendirmede düşüş her seferinde motorun güçlü bölgesinde kalır.",
    "Hangi viteste hangi hızda kaç devirde olacağınızı gösterir."),
   ("Gear/speed chart",
    "One rpm-vs-speed line per gear. Each upshift drops the revs by the step between ratios; good spacing keeps "
    "every drop inside the engine's strong band.",
    "Shows which rpm you'll be at for a given speed in each gear."))
_k("traction_chart",
   ("Çekiş kuvveti diyagramı",
    "Her viteste tekerlekten yola giden kuvvet ve aracı yavaşlatan direnç (hava + yuvarlanma). Kuvvet "
    "dirence eşit olduğu yerde araç hızlanamaz: son hız oradadır.",
    "Arabayı ileri iten kuvvet ile onu frenleyen dirençlerin karşılaştırması."),
   ("Tractive force chart",
    "Force at the road in every gear against the resistance slowing the car (air + rolling). Where force equals "
    "resistance the car stops gaining speed: that is top speed.",
    "Pushing force compared with the forces holding the car back."))

# ======================================================================= DRIVELINE
_k("ring_gear",
   ("Çember dişli (ayna)",
    "Pinyon tarafından döndürülen büyük dişli; diferansiyel kutusuna cıvatalıdır. Diş sayısı oranı "
    "diferansiyel (son) oranını verir: tüm viteslerde tekerlek devri bir de buna bölünür.",
    "Diferansiyeldeki büyük dişli; son hız oranını belirler."),
   ("Ring gear (crown wheel)",
    "The large gear the pinion drives, bolted to the differential case. Its tooth ratio is the final drive: wheel "
    "speed is divided by it in every gear.",
    "The big gear in the differential that sets the final ratio."))
_k("pinion",
   ("Pinyon",
    "Şaftın ucundaki küçük konik dişli. Dönmeyi 90° çevirerek çember dişliye aktarır (arkadan itişte). "
    "Önden çekişte şanzımanın içinde düz bir dişlidir.",
    "Çember dişliyi çeviren küçük dişli."),
   ("Pinion",
    "The small bevel gear at the end of the propshaft. It turns the drive through 90° into the ring gear (RWD). In "
    "FWD cars it is a spur gear inside the transaxle.",
    "The small gear that drives the ring gear."))
_k("spider",
   ("Uydu dişliler",
    "Diferansiyel kutusuyla birlikte dönen ve kendi eksenlerinde de dönebilen küçük dişliler. Düz yolda "
    "dönmezler, iki tekerlek eşit hızla gider. Virajda dönmeye başlarlar: dış tekerlek ne kadar hızlanırsa "
    "iç tekerlek o kadar yavaşlar. Ortalama hız hep kutunun hızıdır.",
    "Virajda iç ve dış tekerleğin farklı hızda dönmesine izin veren küçük dişliler."),
   ("Spider (planet) gears",
    "Small gears that ride round with the case and can also spin on their own pins. Straight ahead they don't spin "
    "and both wheels turn together. In a turn they start spinning: the outer wheel speeds up exactly as much as "
    "the inner slows down. The average is always the case speed.",
    "Small gears that let inner and outer wheels turn at different speeds in a corner."))
_k("side_gears",
   ("Yan dişliler (aks dişlileri)",
    "Uydu dişlilere geçen ve aks millerini taşıyan dişliler. Açık diferansiyelde iki yan dişliye giden "
    "tork her zaman eşittir — tutunması az olan tekerlek ikisinin de torkunu sınırlar.",
    "Akslara bağlı, tekerlekleri çeviren dişliler."),
   ("Side gears",
    "The gears meshing with the spiders and carrying the half-shafts. In an open diff the torque to both is always "
    "equal — the wheel with less grip limits both.",
    "The gears on the axle shafts that turn the wheels."))
_k("lsd",
   ("Kavramalı kısmi kilitli diferansiyel (LSD)",
    "İçindeki sürtünme plakaları iki yan dişliyi birbirine bağlamaya çalışır. Kilitlenme torku = ön yük + "
    "oran × giriş torku. Böylece tutunması iyi olan tekerleğe, kayan tekerlekten daha fazla tork gidebilir.",
    "Bir tekerlek kayınca torku diğerine aktaran diferansiyel."),
   ("Clutch-type limited-slip diff",
    "Friction plates inside try to tie the side gears together. Locking torque = preload + ramp × input torque, so "
    "the wheel with grip can take more torque than the one that is slipping.",
    "A differential that sends torque to the gripping wheel when the other slips."))
_k("torsen",
   ("Torsen diferansiyel",
    "Sonsuz vida dişlileriyle çalışır; tork dağılım oranı (TBR) kadar fazlasını tutunan tekerleğe verir. "
    "Örneğin TBR 3 ise iyi tekerlek kötüsünün üç katı tork alabilir. Kötü tekerlek havadaysa (sıfır tork) "
    "tıpkı açık diferansiyel gibi davranır.",
    "Dişlilerin sürtünmesiyle torku iyi tutunan tekerleğe kaydıran diferansiyel."),
   ("Torsen differential",
    "Uses worm gears; it gives the gripping wheel up to the torque bias ratio (TBR) times what the other wheel "
    "takes. With TBR 3, the good wheel can carry three times as much. If one wheel is in the air (zero torque) it "
    "behaves like an open diff.",
    "A gear-friction differential that shifts torque towards the wheel with grip."))
_k("halfshaft",
   ("Aks mili ve homokinetik mafsal",
    "Diferansiyelden tekerleğe tork taşır. Homokinetik (CV) mafsal, süspansiyon hareket edip tekerlek "
    "dönerken bile milin sabit hızla dönmesini sağlar.",
    "Diferansiyeli tekerleğe bağlayan mil."),
   ("Half-shaft & CV joint",
    "Carries torque from diff to wheel. The constant-velocity joint keeps the shaft turning at a steady speed even "
    "while the suspension moves and the wheel steers.",
    "The shaft that links the differential to the wheel."))
_k("propshaft",
   ("Kardan mili",
    "Arkadan itiş ve dört çekerde şanzımanı arka diferansiyele bağlayan uzun mil.",
    "Motorun gücünü arka tekerleklere götüren uzun mil."),
   ("Propeller shaft",
    "The long shaft linking gearbox and rear differential in RWD and AWD cars.",
    "The long shaft that takes power to the rear wheels."))
_k("transfer",
   ("Transfer kutusu / merkez diferansiyel",
    "Dört çekerde torku ön ve arka aks arasında böler. Oran ön/arka dağılımı belirler; arka ağırlıklı "
    "dağılım aracı daha çevik, ön ağırlıklı daha dengeli yapar.",
    "Gücü ön ve arka tekerlekler arasında paylaştıran kutu."),
   ("Transfer case / centre diff",
    "Splits torque between front and rear axles in AWD. The split sets the balance: rear-biased feels more agile, "
    "front-biased more stable.",
    "The box that shares power between front and rear wheels."))

# ======================================================================= BODY / AERO
_k("profile",
   ("Gövde profili",
    "Aracın yandan görünüşü. Noktaları sürükleyerek tasarlayabilirsiniz. Ön camın eğimi, tavanın arkaya "
    "doğru inişi ve arka kesitin keskinliği havanın gövdeden ne zaman ayrılacağını belirler; ayrılan "
    "akış arkada düşük basınçlı bir girdap bırakır ve sürüklemenin çoğu buradan gelir.",
    "Arabanın yandan görünen şekli; noktaları çekip değiştirebilirsiniz."),
   ("Body profile",
    "The car seen from the side. Drag the points to design it. The windscreen rake, the roof's fall towards the "
    "tail and the sharpness of the cut-off decide where the air separates; separated flow leaves a low-pressure "
    "wake behind the car, and most drag comes from there.",
    "The car's side shape — drag the points to change it."))
_k("drag",
   ("Hava direnci (sürükleme)",
    "F = ½ · ρ · Cd · A · v². Hızın karesiyle büyür, yenmek için gereken güç ise hızın küpüyle: 200 km/s'te "
    "100 km/s'tekinin sekiz katı güç gerekir. Cd şekli, A ön alanı anlatır; ikisinin çarpımı (Cd·A) asıl önemli sayıdır.",
    "Havanın arabayı geri itmesi; hız iki katına çıkınca dört katına çıkar."),
   ("Aerodynamic drag",
    "F = ½ · ρ · Cd · A · v². It grows with the square of speed, and the power to beat it with the cube: 200 km/h "
    "needs eight times the power of 100 km/h. Cd is shape, A is frontal area; their product Cd·A is what counts.",
    "Air pushing the car back — double the speed, four times the force."))
_k("downforce",
   ("Bastırma kuvveti",
    "Negatif kaldırma. Lastikleri yola bastırır ve tutunmayı kütle eklemeden artırır. Bedeli ek sürüklemedir. "
    "Ön/arka dağılımı viraj karakterini değiştirir: arkada fazlası yüksek hızda aracı önden kaçırmaya yatkın yapar.",
    "Havanın arabayı yere bastırması; virajda daha çok tutunma sağlar."),
   ("Downforce",
    "Negative lift. It presses the tyres into the road and adds grip without adding mass, at the price of extra "
    "drag. Its front/rear split changes the balance: more at the rear makes the car understeer at speed.",
    "Air pushing the car down onto the road for more grip in corners."))
_k("wing",
   ("Arka kanat",
    "Ters çevrilmiş bir uçak kanadı. Açısı büyüdükçe bastırma artar, belli bir açıdan sonra akış kanattan "
    "ayrılır (stall) ve yalnızca sürükleme kalır.",
    "Arabayı arkadan yere bastıran ters kanat."),
   ("Rear wing",
    "An upside-down aircraft wing. More angle means more downforce until the flow separates (stall) and only drag "
    "remains.",
    "An upside-down wing that pushes the tail down."))
_k("cog",
   ("Ağırlık merkezi",
    "Aracın bütün kütlesinin toplandığı kabul edilen nokta. Ne kadar alçaksa hızlanma, frenleme ve "
    "virajda o kadar az yük transferi olur: ΔF = m · a · h / L.",
    "Arabanın denge noktası; alçak olması iyidir."),
   ("Centre of gravity",
    "The point where the car's mass can be thought to act. The lower it is, the less load transfers under "
    "acceleration, braking and cornering: ΔF = m · a · h / L.",
    "The car's balance point — lower is better."))
_k("wheelbase",
   ("Dingil mesafesi",
    "Ön ve arka aks arası. Uzun dingil düz yolda dengeli ve konforlu, kısa dingil çevik ama gergin bir "
    "araç verir. Yük transferi de dingil mesafesine bölünür.",
    "Ön ve arka tekerlek arası mesafe."),
   ("Wheelbase",
    "The distance between front and rear axles. Long is stable and comfortable, short is agile but nervous. Load "
    "transfer is divided by it too.",
    "The distance between front and rear wheels."))
_k("stream",
   ("Akım çizgileri",
    "Havanın gövde çevresindeki yolları. Sıklaştıkları yerde hava hızlanır ve basınç düşer (Bernoulli). "
    "Tavan üstünde hızlanan hava kaldırma, arkadaki ayrılma bölgesi sürükleme üretir.",
    "Havanın arabanın çevresinden nasıl aktığı."),
   ("Streamlines",
    "The paths of air around the body. Where they crowd, air speeds up and pressure drops (Bernoulli). Air "
    "accelerating over the roof makes lift; the separated region at the back makes drag.",
    "How the air flows around the car."))

# ======================================================================= SUSPENSION
_k("spring",
   ("Yay",
    "Aracın ağırlığını taşır ve tümseklerde enerji depolar. Tekerlekteki etkin sertlik = yay sertliği × "
    "hareket oranı². Yay ve yaylı kütle doğal frekansı belirler: f = √(k/m) / 2π; binek araçlarda 1–1,5 Hz, "
    "yarış araçlarında 2–3 Hz.",
    "Arabayı taşıyan ve tümsekleri yumuşatan yay."),
   ("Spring",
    "Carries the car's weight and stores energy over bumps. Effective rate at the wheel = spring rate × motion ratio². "
    "Spring and sprung mass set the natural frequency f = √(k/m) / 2π: 1–1.5 Hz for road cars, 2–3 Hz for racers.",
    "The spring that holds the car up and soaks up bumps."))
_k("damper",
   ("Amortisör",
    "Yayın depoladığı enerjiyi ısıya çevirerek salınımı söndürür; kuvveti hızla orantılıdır (F = c · v). "
    "Sönüm oranı ζ ≈ 0,3 konforlu, 0,6–0,7 sıkı ve kontrollüdür. Amortisör yoksa araç tümsekten sonra "
    "uzun süre zıplar.",
    "Yayın zıplamasını durduran yağlı silindir."),
   ("Damper (shock absorber)",
    "Turns the spring's stored energy into heat and kills the oscillation; its force is proportional to speed "
    "(F = c · v). A damping ratio ζ ≈ 0.3 is comfortable, 0.6–0.7 firm and controlled. Without one the car keeps "
    "bouncing after a bump.",
    "The oil-filled cylinder that stops the spring from bouncing."))
_k("upper_arm",
   ("Üst salıncak",
    "Çift salıncaklı süspansiyonda aks taşıyıcının üst ucunu tutar. Alt salıncaktan kısa olursa tekerlek "
    "içeri basıldıkça üstü içe yatar: negatif kamber kazancı, virajda dış lastiğin düz basmasını sağlar.",
    "Tekerleği üstten tutan kol."),
   ("Upper wishbone",
    "Holds the top of the upright in a double-wishbone suspension. Shorter than the lower arm, it tips the wheel "
    "top inwards as it rises: negative camber gain that keeps the outer tyre flat in a corner.",
    "The arm holding the wheel from above."))
_k("lower_arm",
   ("Alt salıncak",
    "Aks taşıyıcının alt ucunu gövdeye bağlar; tekerleğin yükünün çoğunu taşır. Gövde bağlantılarındaki "
    "lastik burçlar konforu, bilyalı mafsallar hassasiyeti belirler.",
    "Tekerleği alttan tutan kol."),
   ("Lower arm",
    "Links the bottom of the upright to the body and carries most of the wheel load. Rubber bushes at the body "
    "give comfort, ball joints give precision.",
    "The arm holding the wheel from below."))
_k("upright",
   ("Aks taşıyıcı (porya)",
    "Tekerlek rulmanını, fren kaliperini ve direksiyon kolunu taşıyan parça. Salıncakların uçları ona bağlanır.",
    "Tekerleğin takıldığı parça."),
   ("Upright (knuckle)",
    "Carries the wheel bearing, the brake caliper and the steering arm. The arms' outer joints attach to it.",
    "The part the wheel is mounted on."))
_k("strut",
   ("MacPherson gergisi",
    "Amortisör gövdesi aynı zamanda aks taşıyıcının üst bağlantısıdır; üstte doğrudan kaporta kulesine "
    "bağlanır. Ucuz ve az yer kaplar ama tekerlek yukarı çıkınca kamber kazancı zayıftır.",
    "Yay ve amortisörü tek parça olan basit süspansiyon."),
   ("MacPherson strut",
    "The damper body doubles as the upper link of the upright and bolts straight to the body tower. Cheap and "
    "compact, but camber gain in bump is poor.",
    "A simple suspension where spring and damper form one unit."))
_k("arb",
   ("Viraj demiri",
    "İki tekerleği birbirine bağlayan burulma çubuğu. Tekerlekler birlikte hareket ederken çalışmaz; "
    "virajda biri basılıp diğeri kalkınca burulur ve gövdenin yatmasını azaltır. Öndeki sertlik aracı "
    "önden, arkadaki arkadan kaçırmaya yatkın yapar.",
    "Virajda arabanın yana yatmasını azaltan çubuk."),
   ("Anti-roll bar",
    "A torsion bar linking left and right wheels. It does nothing when both move together; in a corner it twists "
    "and resists body roll. Stiffness at the front adds understeer, at the rear adds oversteer.",
    "A bar that stops the car leaning so much in corners."))
_k("tyre_spring",
   ("Lastik yaylanması",
    "Lastiğin kendisi de bir yaydır (≈ 200–300 N/mm). Yaysız kütle (tekerlek, fren, aks taşıyıcı) bu yay "
    "üzerinde 10–15 Hz'de titreşir; buna tekerlek zıplaması denir.",
    "Lastik de biraz yaylanır; tekerlek bu yüzden titreşebilir."),
   ("Tyre spring",
    "The tyre itself is a spring (≈ 200–300 N/mm). Unsprung mass (wheel, brake, upright) bounces on it at "
    "10–15 Hz: wheel hop.",
    "The tyre springs a little too — that's why wheels can hop."))
_k("camber",
   ("Kamber",
    "Tekerleğin önden bakınca dikeyle yaptığı açı. Üstü içe yatıksa negatiftir. Virajda gövde yatarken "
    "dış tekerlek pozitife gider; biraz statik negatif kamber ve iyi kamber kazancı lastiği düz basık tutar.",
    "Tekerleğin içe ya da dışa eğikliği."),
   ("Camber",
    "The wheel's tilt from vertical seen from the front; top-in is negative. As the body rolls, the outer wheel "
    "goes positive; some static negative camber and good camber gain keep the tyre flat.",
    "How much the wheel leans in or out."))
_k("sprung",
   ("Yaylı ve yaysız kütle",
    "Yayların taşıdığı kütle (gövde, motor, yolcular) yaylı; yayın altında kalan (tekerlek, fren, aks taşıyıcı) "
    "yaysızdır. Yaysız kütle ne kadar hafifse lastik yolu o kadar iyi takip eder.",
    "Yayların üstündeki ve altındaki ağırlık."),
   ("Sprung and unsprung mass",
    "What the springs carry (body, engine, people) is sprung; what lies below them (wheel, brake, upright) is "
    "unsprung. The lighter the unsprung mass, the better the tyre follows the road.",
    "Weight above and below the springs."))
_k("road",
   ("Yol girdisi",
    "Çeyrek araç modelinin altındaki yol. Tekerlek bunu lastik yayı üzerinden hisseder; gövdeye yay ve "
    "amortisörden ne kadar geçtiği konforu belirler.",
    "Arabanın üzerinden geçtiği tümsek ya da çukur."),
   ("Road input",
    "The road under the quarter-car model. The wheel feels it through the tyre spring; how much of it reaches the "
    "body through spring and damper is ride comfort.",
    "The bump or hole the car drives over."))

# ======================================================================= BRAKES
_k("pedal",
   ("Fren pedalı",
    "Kaldıraçtır: ayağınızın kuvveti pedal oranıyla (≈ 3–4) çarpılıp hidrovaka gider.",
    "Ayağınızla bastığınız pedal."),
   ("Brake pedal",
    "A lever: your foot force is multiplied by the pedal ratio (≈ 3–4) and passed to the booster.",
    "The pedal your foot presses."))
_k("booster",
   ("Hidrovak (fren servosu)",
    "Motorun emme vakumunu (ya da elektrikli pompayı) kullanarak pedal kuvvetini 4–8 kat büyütür.",
    "Frene basmayı kolaylaştıran yardımcı."),
   ("Brake booster",
    "Uses engine vacuum (or an electric pump) to multiply pedal force 4–8 times.",
    "The helper that makes braking easy on your foot."))
_k("master",
   ("Ana merkez",
    "Kuvveti hidrolik basınca çevirir: p = F / A. Sıvı sıkıştırılamaz, bu basınç bütün borulara eşit iletilir. "
    "Güvenlik için iki ayrı devre vardır.",
    "Pedal kuvvetini fren hidroliğinin basıncına çeviren silindir."),
   ("Master cylinder",
    "Turns force into hydraulic pressure: p = F / A. Fluid doesn't compress, so the pressure reaches every line "
    "equally. There are two separate circuits for safety.",
    "The cylinder that turns pedal force into brake-fluid pressure."))
_k("line",
   ("Fren boruları",
    "Basıncı kaliperlere taşır. Kaliper pistonları ana merkezden çok daha büyük olduğu için kuvvet burada "
    "yeniden büyür (Pascal yasası).",
    "Fren hidroliğini tekerleklere götüren borular."),
   ("Brake lines",
    "Carry pressure to the calipers. Caliper pistons are much bigger than the master cylinder, so force is "
    "multiplied again (Pascal's law).",
    "The pipes taking brake fluid to the wheels."))
_k("caliper",
   ("Kaliper",
    "Pistonları balataları diske bastırır. Kıskaç kuvveti = basınç × piston alanı; fren torku = kıskaç × 2 "
    "yüzey × balata sürtünmesi × etkin yarıçap.",
    "Balatayı diske sıkıştıran kıskaç."),
   ("Caliper",
    "Its pistons push the pads onto the disc. Clamp = pressure × piston area; brake torque = clamp × 2 faces × pad "
    "friction × effective radius.",
    "The clamp that squeezes the pads onto the disc."))
_k("disc",
   ("Fren diski",
    "Aracın hareket enerjisi burada ısıya dönüşür: 100 km/s'ten tek bir duruş ön diskleri onlarca derece "
    "ısıtır. Havalandırmalı diskin iç kanatları ısıyı atar. Büyük disk daha uzun kaldıraç kolu ve daha çok "
    "ısı kütlesi demektir.",
    "Tekerlekle dönen, balatanın sıkıştığı disk; frenleme enerjisi burada ısıya dönüşür."),
   ("Brake disc",
    "The car's kinetic energy becomes heat here: one stop from 100 km/h heats the front discs by tens of degrees. "
    "Vanes inside a vented disc pump the heat out. A bigger disc gives a longer lever and more thermal mass.",
    "The disc that turns with the wheel; braking energy becomes heat here."))
_k("pad",
   ("Balata",
    "Diske sürtünen malzeme. Sürtünme katsayısı (0,35–0,5) sıcaklıkla değişir; aşırı ısınınca düşer ve "
    "'fren yorulması' başlar.",
    "Diske sürtünüp arabayı durduran parça."),
   ("Brake pad",
    "The friction material against the disc. Its friction (0.35–0.5) changes with temperature and falls when "
    "overheated — brake fade.",
    "The block that rubs on the disc to stop the car."))
_k("abs",
   ("ABS",
    "Tekerlek kilitlenmek üzereyken basıncı saniyede 15–20 kez düşürüp yeniden artırır. Lastik en yüksek "
    "sürtünmesinin bulunduğu %10–20 kayma bölgesinde tutulur ve direksiyon hâkimiyeti korunur.",
    "Frende tekerleklerin kilitlenmesini önleyen sistem."),
   ("ABS",
    "When a wheel is about to lock it drops and rebuilds pressure 15–20 times a second, holding the tyre near "
    "10–20 % slip where friction peaks, and keeping steering control.",
    "The system that stops the wheels locking under braking."))
_k("bias",
   ("Fren dengesi",
    "Fren torkunun öne giden payı. Frenlemede yük öne geçtiği için ön aks daha çok fren taşıyabilir. İdeal "
    "denge yükle aynı orandadır; ön fazla olursa önce ön kilitlenir (dengeli), arka fazla olursa araç "
    "arkadan döner (tehlikeli).",
    "Fren kuvvetinin ön ve arka arasında paylaşımı."),
   ("Brake bias",
    "The share of brake torque at the front. Load moves forward under braking, so the front can take more. Ideal "
    "bias matches the load; too much front locks the fronts first (stable), too much rear spins the car (dangerous).",
    "How braking force is shared between front and rear."))

# ======================================================================= STEERING
_k("steering_wheel",
   ("Direksiyon simidi",
    "Direksiyon oranı simit açısının tekerlek açısına oranıdır. 14:1'de simidi 140° çevirmek tekerleği 10° "
    "çevirir.",
    "Sürücünün çevirdiği simit."),
   ("Steering wheel",
    "The steering ratio is wheel angle over road-wheel angle. At 14:1, turning 140° moves the tyres 10°.",
    "The wheel the driver turns."))
_k("rack",
   ("Kremayer ve pinyon",
    "Direksiyon milinin ucundaki pinyon dişlisi düz bir kremayer dişliyi sağa sola kaydırır; rot kolları "
    "bu hareketi tekerleklere aktarır. Elektrikli destekte motor kremayere ek kuvvet verir.",
    "Simidin dönüşünü sağa-sola harekete çeviren dişli."),
   ("Rack and pinion",
    "A pinion on the column slides a straight toothed rack left and right; tie rods carry that to the wheels. "
    "With electric assist a motor adds force to the rack.",
    "The gear that turns the wheel's rotation into side-to-side movement."))
_k("tie_rod",
   ("Rot kolu",
    "Kremayeri tekerleğin direksiyon koluna bağlar. Rot başlarının boyu toe ayarını değiştirir.",
    "Kremayeri tekerleğe bağlayan çubuk."),
   ("Tie rod",
    "Links the rack to the wheel's steering arm. Its length sets the toe.",
    "The rod linking the rack to the wheel."))
_k("ackermann",
   ("Ackermann geometrisi",
    "Virajda iç tekerlek dıştakinden daha küçük bir daire çizer, bu yüzden daha fazla dönmesi gerekir. "
    "Direksiyon kolları arka aksın ortasına doğru eğilerek bunu sağlar. %100 Ackermann'da iki tekerleğin "
    "eksen çizgileri arka aks üzerinde tek noktada kesişir ve lastikler sürüklenmeden döner.",
    "Virajda iç tekerleğin dıştakinden daha çok dönmesi."),
   ("Ackermann geometry",
    "In a turn the inner wheel follows a smaller circle and must steer more. Steering arms angled toward the rear "
    "axle do that. At 100 % Ackermann both wheels' axes meet at one point on the rear axle and the tyres roll "
    "without scrubbing.",
    "The inner wheel turning more than the outer in a corner."))
_k("turning_circle",
   ("Dönüş çapı",
    "Direksiyon tam kilitteyken dış tekerleğin çizdiği dairenin çapı. Dingil mesafesi büyüdükçe ve teker "
    "açısı küçüldükçe büyür.",
    "Arabanın tam dönebileceği en küçük daire."),
   ("Turning circle",
    "The diameter of the circle the outer wheel traces at full lock. It grows with wheelbase and shrinks with "
    "more lock.",
    "The smallest circle the car can turn in."))

# ======================================================================= TYRES
_k("tread",
   ("Sırt (diş) ve hamur",
    "Yolla temas eden kauçuk. Yumuşak hamur daha çok tutunur ama çabuk aşınır. Diş desenleri suyu dışarı "
    "atar; kuru yolda en çok tutunan yüzey desensizdir (slick).",
    "Lastiğin yola değen tırtıklı yüzü."),
   ("Tread & compound",
    "The rubber that meets the road. Softer compounds grip more but wear faster. The pattern clears water; on a dry "
    "road the grippiest surface is plain (a slick).",
    "The grooved face of the tyre that touches the road."))
_k("sidewall",
   ("Yanak",
    "Lastiğin yan yüzü. Yüksekliği = genişlik × seri (225/45'te 101 mm). Kısa yanak keskin direksiyon "
    "tepkisi, uzun yanak konfor verir. Ölçü yazısı buradadır.",
    "Lastiğin yan duvarı; ölçüsü burada yazar."),
   ("Sidewall",
    "The tyre's side. Height = width × aspect ratio (101 mm on a 225/45). A short sidewall sharpens steering, a "
    "tall one adds comfort. The size code is printed here.",
    "The side wall of the tyre, where the size is printed."))
_k("belt",
   ("Çelik kuşak ve karkas",
    "Sırtın altındaki çelik teller lastiği düz tutar; karkas katları yanakları taşır. Radyal lastikte "
    "karkas telleri tekerlek merkezinden dışarı doğru ışınsal uzanır.",
    "Lastiğin içindeki, şeklini koruyan tel katmanlar."),
   ("Steel belts & carcass",
    "Steel cords under the tread keep it flat; the carcass plies carry the sidewalls. In a radial tyre the carcass "
    "cords run radially out from the wheel centre.",
    "The cord layers inside that hold the tyre's shape."))
_k("rim",
   ("Jant",
    "Lastiği taşıyan metal tekerlek. Ölçüsü inç olarak verilir (R17 = 17 inç). Lastiğin topuğu jantın "
    "omzuna oturur ve hava basıncıyla orada tutulur.",
    "Lastiğin takıldığı metal tekerlek."),
   ("Rim",
    "The metal wheel carrying the tyre, sized in inches (R17 = 17 in). The bead seats on the rim shoulder and air "
    "pressure keeps it there.",
    "The metal wheel the tyre fits on."))
_k("contact",
   ("Temas yüzeyi",
    "Lastiğin yola değen avuç içi kadar alan. Yaklaşık olarak alan = yük ÷ lastik basıncı. Arabanın bütün "
    "ivmelenme, frenleme ve viraj kuvvetleri bu dört küçük alandan geçer.",
    "Lastiğin yola değen avuç içi kadar parça."),
   ("Contact patch",
    "The palm-sized area where tyre meets road. Roughly area = load ÷ inflation pressure. Every accelerating, "
    "braking and cornering force passes through these four small patches.",
    "The palm-sized bit of tyre actually touching the road."))
_k("slip",
   ("Kayma ve Pacejka formülü",
    "Lastik kuvvet üretmek için biraz kaymak zorundadır. Boyuna kuvvet kayma oranıyla, yanal kuvvet kayma "
    "açısıyla önce hızla artar, tepe noktasından (≈ %10–15 / 6–10°) sonra düşer. Pacejka'nın 'sihirli "
    "formülü' bu eğriyi F = D · sin(C · atan(Bx − E(Bx − atan Bx))) ile tarif eder.",
    "Lastik tutunmak için biraz kaymalıdır; fazla kayarsa tutunma azalır."),
   ("Slip & the Pacejka formula",
    "A tyre must slip a little to make force. Longitudinal force rises with slip ratio and lateral force with slip "
    "angle, peaks (≈ 10–15 % / 6–10°) and then falls. Pacejka's 'magic formula' "
    "F = D · sin(C · atan(Bx − E(Bx − atan Bx))) describes the curve.",
    "A tyre has to slip a little to grip — slip too much and grip drops."))
_k("size_code",
   ("Lastik ölçüsü",
    "225/45 R17: 225 mm genişlik, yanak genişliğin %45'i, R radyal yapı, 17 inç jant. Toplam çap = jant "
    "+ 2 × yanak; yuvarlanma çevresi hız göstergesini ve son oranı etkiler.",
    "Lastiğin yanındaki 225/45 R17 gibi ölçü yazısı."),
   ("Tyre size",
    "225/45 R17: 225 mm wide, sidewall 45 % of width, R for radial, 17-inch rim. Overall diameter = rim + 2 × "
    "sidewall; rolling circumference affects the speedometer and effective gearing.",
    "The 225/45 R17-style code on the side of the tyre."))

# ======================================================================= PERFORMANCE
_k("speedo",
   ("Hız göstergesi",
    "Tekerlek devrinden hesaplanır: v = ω · r. Lastik ölçüsünü değiştirirseniz gerçek hız değişir.",
    "Arabanın hızını gösterir."),
   ("Speedometer",
    "Worked out from wheel speed: v = ω · r. Change the tyre size and the true speed changes.",
    "Shows how fast the car is going."))
_k("tacho",
   ("Devir göstergesi",
    "Krank milinin dakikadaki devri. Kırmızı bölge motorun güvenle dönebileceği sınırdır.",
    "Motorun dakikada kaç tur döndüğünü gösterir."),
   ("Tachometer",
    "Crankshaft revolutions per minute. The red zone is the limit the engine can safely spin to.",
    "Shows how many times a minute the engine is turning."))
_k("launch",
   ("Kalkış",
    "İlk metrelerde ya debriyaj ya da lastik sınırdır: motor torku × 1. vites × son oran ÷ tekerlek yarıçapı "
    "tutunmayı aşarsa tekerlek patinaj yapar. Hızlanırken yük arkaya geçer; bu yüzden arkadan itiş ve "
    "dört çeker daha iyi kalkar.",
    "Arabanın yerinden fırladığı ilk saniyeler."),
   ("Launch",
    "In the first metres either the clutch or the tyres are the limit: if torque × first gear × final drive ÷ wheel "
    "radius beats the grip, the wheels spin. Load moves rearward as you accelerate, which is why RWD and AWD launch better.",
    "The first seconds as the car takes off."))
_k("track",
   ("Test pisti",
    "Araç düz bir pistte tam gazla kalkar; her 10 ms'de motor torku, vites, patinaj, hava direnci ve aks "
    "yükleri hesaplanır. Sonuçlar ölçülen 0–100, 402 m ve son hız değerleridir.",
    "Arabanın sanal olarak hızlandırıldığı düz pist."),
   ("Test track",
    "The car launches flat-out down a straight; every 10 ms engine torque, gear, wheelspin, drag and axle loads are "
    "computed. The results are the measured 0–100, quarter-mile and top speed.",
    "The straight where the car is virtually run."))

# ======================================================================= OVERVIEW / GARAGE
_k("car",
   ("Araç",
    "Bütün sistemler birlikte: motor torku şanzımanda çoğalır, diferansiyelde bölünür, lastikte kuvvete "
    "döner; kaporta havayı yarar, süspansiyon lastiği yolda tutar, frenler enerjiyi ısıya çevirir. Bir "
    "parçayı değiştirmek hepsini etkiler.",
    "Bütün parçaların birlikte çalıştığı makine."),
   ("Car",
    "Every system together: engine torque is multiplied in the gearbox, split in the differential and becomes force "
    "at the tyre; the body cuts through the air, the suspension keeps the tyre on the road, the brakes turn energy "
    "into heat. Change one part and all of it changes.",
    "The machine where every part works together."))
_k("fuel_tank",
   ("Yakıt deposu",
    "Genellikle arka koltuğun altında, ağırlık merkezine yakın ve çarpışmadan korunacak yerdedir. Dolu ya "
    "da boş olması ağırlığı 40–50 kg değiştirir.",
    "Yakıtın durduğu depo."),
   ("Fuel tank",
    "Usually under the rear seat, close to the centre of gravity and away from crash zones. Full or empty changes "
    "the mass by 40–50 kg.",
    "Where the fuel is kept."))
_k("radiator",
   ("Radyatör",
    "Soğutma suyunun ısısını havaya verir. Ön ızgaradan giren hava radyatörden geçerken soğutur ama "
    "sürüklemeyi de artırır.",
    "Motor suyunu soğutan petek."),
   ("Radiator",
    "Gives coolant heat to the air. Air through the front grille cools it but adds drag.",
    "The honeycomb that cools the engine's coolant."))

_k("vvt",
   ("Değişken supap zamanlaması (VVT)",
    "Eksantrik milinin krank miline göre açısını motor çalışırken değiştiren düzen. Düşük devirde emme "
    "kamı ileri alınır: emme supabı erken kapanır, piston karışımı geri itemez ve tork artar. Yüksek "
    "devirde geri alınır: geç kapanan supap gazın ataletinden yararlanır. Egzoz kamını geciktirmek "
    "bindirmeyi büyütür (iç EGR) ve genişlemeyi uzatır. torquez tam aralığı rölantide, hiçbirini "
    "kırmızı çizginin %80'inde kullanır.",
    "Supapların açılma anını devire göre kaydıran sistem; hem altta hem üstte güç sağlar."),
   ("Variable valve timing (VVT)",
    "Changes the camshaft's angle relative to the crank while the engine runs. At low rpm the intake cam is "
    "advanced: the intake valve closes early, the piston cannot push charge back and torque rises. At high rpm "
    "it is retarded so the late-closing valve uses the gas column's momentum. Retarding the exhaust cam widens "
    "overlap (internal EGR) and lengthens expansion. torquez uses the full range at idle and none at 80 % of "
    "redline.",
    "Shifts when the valves open with rpm, for power both low and high."))
_k("woschni",
   ("Duvar ısı geçişi (Woschni)",
    "Yanma gazının ısısının bir kısmı silindir duvarına, kafaya ve piston tepesine geçer ve işe dönüşmez. "
    "Woschni bağıntısı ısı taşınım katsayısını basınç, sıcaklık ve gaz hızından hesaplar: "
    "h = 3,26 · B^-0,2 · p^0,8 · T^-0,55 · w^0,8. Gaz hızı w ortalama piston hızına ve yanmanın "
    "eklediği basınca bağlıdır. Kayıp düşük devirde büyüktür, çünkü gazın duvara değme süresi uzundur.",
    "Yanan gazın ısısının bir kısmı duvarlara kaçar; özellikle düşük devirde."),
   ("Wall heat transfer (Woschni)",
    "Some of the burning gas's heat flows into the liner, head and piston crown and never becomes work. Woschni's "
    "correlation gives the heat-transfer coefficient from pressure, temperature and gas velocity: "
    "h = 3.26 · B^-0.2 · p^0.8 · T^-0.55 · w^0.8. The velocity w follows mean piston speed plus the pressure "
    "rise of combustion. The loss is largest at low rpm, where the gas touches the walls for longer.",
    "Part of the burning gas's heat escapes into the walls, especially at low rpm."))
_k("header",
   ("Ayarlı egzoz manifoldu",
    "Egzoz supabı açılınca boruya bir basınç dalgası çıkar; boru ucunda yansıyan negatif dalga doğru "
    "devirde supaba geri vardığında silindiri emerek boşaltır ve taze karışımın girişine yardım eder. "
    "Boru boyu bu devri belirler: uzun boru düşük, kısa boru yüksek devre ayarlıdır. Ayarın biraz "
    "altında küçük bir tork çukuru oluşur.",
    "Doğru uzunlukta egzoz boruları silindiri daha iyi boşaltır."),
   ("Tuned exhaust header",
    "When the exhaust valve opens a pressure wave runs down the pipe; the negative wave reflected from its end "
    "returns at the right rpm, sucks the cylinder empty and helps the fresh charge in. Pipe length sets that rpm: "
    "long pipes tune low, short pipes high. A small dip appears a little below the tuned speed.",
    "Exhaust pipes of the right length empty the cylinder better."))
_k("crank_type",
   ("Krank yapısı ve ateşleme aralığı",
    "V motorda iki sıranın silindirleri ayrı muylulara bağlıysa her silindir eşit aralıkla ateşlenir "
    "(çapraz düzlemli V8, ayrık muylulu V6). Bir çift aynı muyluyu paylaşırsa ikincisi bir V açısı sonra "
    "ateşlenir: 90° V6'da 90°/150° aralıklı 'tek-ateşli' düzen, V8'de düz düzlemli krank çıkar. Düz düzlemli "
    "V8 daha hafif krank ve daha hızlı devirlenme sağlar ama ikinci derece titreşim bırakır.",
    "Silindirlerin krank miline bağlanış şekli; sesi, titreşimi ve ateşleme ritmini belirler."),
   ("Crank type and firing interval",
    "If the two banks of a V engine have their own crankpins every cylinder fires at equal intervals (cross-plane "
    "V8, split-pin V6). If a pair shares one pin, the second fires one bank angle later: a 90° V6 becomes 'odd-fire' "
    "at 90°/150°, and a V8 becomes flat-plane. A flat-plane V8 has a lighter crank and revs faster but leaves a "
    "second-order shake.",
    "How the cylinders hang on the crank: it sets the sound, the vibration and the firing rhythm."))
_k("turbo_lag",
   ("Turbo gecikmesi",
    "Gaza basıldığında egzoz akışının türbini hızlandırması zaman alır; basınç kademeli olarak oluşur. "
    "torquez bunu zaman sabitiyle modeller: tam basınca yaklaşma her τ saniyede kalan farkın %63'ü kadardır. "
    "Manuel viteste gaz kesilince basınç düşer, çift kavramada neredeyse korunur.",
    "Turbonun gaza basınca hemen değil biraz sonra devreye girmesi."),
   ("Turbo lag",
    "When you open the throttle the exhaust needs time to spin the turbine up; boost builds gradually. torquez "
    "models it with a time constant: every τ seconds boost closes 63 % of the remaining gap. Lifting for a manual "
    "shift lets boost fall; a dual-clutch shift keeps nearly all of it.",
    "The turbo coming in a moment after you press the throttle, not at once."))

_k("sun_gear",
   ("Güneş dişli",
    "Planet dişli setinin ortasındaki dişli. Otomatik şanzımanda genellikle türbin milinden tahrik edilir "
    "ya da bir fren bandıyla durdurulur.",
    "Planet setinin ortadaki küçük dişlisi."),
   ("Sun gear",
    "The gear at the centre of a planetary set. In an automatic it is usually driven from the turbine shaft "
    "or held still by a brake band.",
    "The small gear in the middle of a planetary set."))
_k("planets",
   ("Planet dişliler",
    "Güneş dişli ile çember dişli arasında dönen ve taşıyıcıya bağlı dişliler. Hem kendi eksenleri etrafında "
    "hem de taşıyıcıyla birlikte güneşin çevresinde dönerler. Hızlar Willis denklemine uyar: "
    "S·ω_güneş + R·ω_çember = (S+R)·ω_taşıyıcı.",
    "Güneşin etrafında dönen küçük dişliler."),
   ("Planet gears",
    "Gears between sun and ring, mounted on the carrier. They spin on their own pins and also orbit the sun with "
    "the carrier. The speeds obey Willis' equation: S·ω_sun + R·ω_ring = (S+R)·ω_carrier.",
    "The small gears that orbit the sun."))
_k("carrier",
   ("Planet taşıyıcı",
    "Planet dişlilerin millerini taşıyan parça. Güneş girişken çember tutulursa taşıyıcı yavaş döner (kısa "
    "oran, 1 + R/S); taşıyıcı girişken güneş tutulursa çember hızlı döner (overdrive); taşıyıcı tutulursa "
    "çember ters döner (geri vites).",
    "Planetleri taşıyan, çıkış ya da giriş olabilen parça."),
   ("Planet carrier",
    "Holds the planet pins. Drive the sun with the ring held and the carrier turns slowly (reduction, 1 + R/S); "
    "drive the carrier with the sun held and the ring overspeeds (overdrive); hold the carrier and the ring turns "
    "backwards (reverse).",
    "The part holding the planets; it can be the input or the output."))
_k("ring_gear_auto",
   ("İç dişli çember",
    "Planet setinin dıştaki iç dişli halkası. Kavrama ve fren paketleri hangi üyenin tahrik edildiğini, "
    "hangisinin tutulduğunu seçer; böylece tek set birkaç farklı oran verir.",
    "Planet setinin dıştaki dişli halkası."),
   ("Ring gear",
    "The internally toothed outer ring of a planetary set. Clutch and brake packs choose which member is driven and "
    "which is held, so one set gives several ratios.",
    "The outer toothed ring of a planetary set."))

_k("bump_steer",
   ("Tümsek direksiyonu (bump steer)",
    "Tekerlek yukarı aşağı hareket ederken kendi kendine dönmesi. Rot kolunun iç mafsalı salıncakların "
    "pivot çizgisinde değilse rot ile salıncak farklı yaylar çizer ve tekerleğin toe açısı değişir. "
    "Tümseklerde aracı yoldan çeker; yarış araçlarında rot yüksekliği bu yüzden milimetrik ayarlanır.",
    "Tümsekte direksiyon çevirmeden tekerleğin kendiliğinden dönmesi."),
   ("Bump steer",
    "The wheel steering by itself as it moves up and down. If the inner tie-rod pivot is not on the line of the "
    "arm pivots, tie rod and arm sweep different arcs and the toe angle changes. It tugs the car off line over bumps; "
    "racing cars set tie-rod height to the millimetre for this reason.",
    "The wheel steering by itself over a bump, without you turning the wheel."))
_k("torsion_beam",
   ("Burulmalı kiriş arka aks",
    "İki arka tekerleği taşıyan çekme kolları bir U kesitli kirişle birbirine kaynaklıdır. Virajda bir "
    "tekerlek basılıp diğeri kalkınca kiriş burulur ve viraj demiri gibi çalışır. Basit, ucuz ve az yer "
    "kaplar; ama iki tekerlek birbirinden tam bağımsız değildir.",
    "İki arka tekerleği bükülebilen bir kirişle bağlayan basit arka aks."),
   ("Torsion-beam rear axle",
    "The trailing arms carrying the rear wheels are welded to a U-section beam. In a corner one wheel rises and the "
    "other drops, the beam twists and acts as an anti-roll bar. Simple, cheap and compact, but the wheels are not "
    "fully independent.",
    "A simple rear axle joining both wheels with a beam that can twist."))
_k("multilink",
   ("Çok bağlantılı süspansiyon",
    "Tekerleği dört-beş ayrı çubukla tutan bağımsız süspansiyon. Her çubuk bir yönü kontrol ettiği için "
    "kamber, toe ve yük altında tekerleğin hareketi ayrı ayrı ayarlanabilir; konfor ile yol tutuşu "
    "arasında iyi bir denge kurar.",
    "Tekerleği birçok küçük kolla tutan, ayarı esnek süspansiyon."),
   ("Multi-link suspension",
    "An independent suspension holding the wheel with four or five separate links. Each link controls one direction, "
    "so camber, toe and the wheel's movement under load can be tuned separately, balancing comfort and grip.",
    "A suspension holding the wheel with several small links, very tunable."))

_k("skidpad",
   ("Viraj çemberi (skidpad)",
    "Araç sabit yarıçaplı bir çemberde, lastiklerin tutabildiği en yüksek hızla döner. Yanal ivme "
    "a = v² / R ile bulunur. Sonuç, ağırlık dağılımına, lastiklere, viraj demirlerine ve yük duyarlılığına "
    "bağlıdır; bastırma kuvveti hız arttıkça tutunmayı büyütür.",
    "Arabanın sabit bir çember etrafında ne kadar hızlı dönebildiği."),
   ("Skidpad",
    "The car circles a fixed radius as fast as the tyres allow. Lateral acceleration is a = v² / R. The result "
    "depends on weight distribution, tyres, anti-roll bars and load sensitivity; downforce adds grip as speed rises.",
    "How fast the car can go round a fixed circle."))
_k("lap",
   ("Pist turu",
    "Dört virajlı kapalı bir pist. Her noktada önce viraj hızı sınırı (tutunma ve bastırma) bulunur; "
    "ileri geçişte motor ve tutunma sınırıyla hızlanma, geri geçişte frenle yavaşlama uygulanır. "
    "Viraj içinde boyuna ve yanal tutunma paylaşılır (sürtünme elipsi). İki hız eğrisinin kesişimi tur hızıdır.",
    "Arabanın kapalı bir pistte bir turu ne kadar sürede bitirdiği."),
   ("Circuit lap",
    "A closed four-corner circuit. At every point the cornering speed limit (grip and downforce) is found first; "
    "a forward pass accelerates within engine and grip limits, a backward pass brakes. Inside corners longitudinal "
    "and lateral grip are shared (friction ellipse). Where the two speed traces meet is the lap.",
    "How long the car takes to go once round a closed circuit."))


def entry(pid: str) -> tuple[str, str, str]:
    loc = knowledge_entry(pid)
    if loc:
        return loc
    e = K.get(pid)
    if not e:
        return (pid, "", "")
    return e.get(lang(), e["en"])
