"""Capitalised words that are not a person on their own. Written by hand, all cases made here.

GROUPS: nations, religions, politics, orientation. Marking one as a person would be wrong and hurtful,
so nothing marks them alone, not even the trees. Beside a first name ("Petr Němec") they are surnames.
NEVER: words that are never part of a name, whatever stands beside them ("Pane Bože", "Jméno: Neuvedeno").
EVERYDAY: surnames that are also ordinary words. They need other proof, or a lower-case word before them.
"""

from .text import fold

# Masculine nouns, in the singular; the feminine with -ka is made from them.
GROUPS = {
    "sk": """Žid Róm Cigán Slovák Čech Moravan Slezan Maďar Nemec Rus Ukrajinec Bielorus Poliak Rakúšan Turek Kurd Arab Vietnamec
        Číňan Japonec Kórejec Ind Pakistanec Afganec Sýrčan Iračan Iránec Izraelčan Palestínčan Egypťan Maročan Alžírčan
        Tunisan Albánec Srb Chorvát Bosniak Slovinec Macedónec Bulhar Rumun Grék Talian Španiel Portugalec Francúz Belgičan
        Holanďan Angličan Brit Škót Ír Walesan Dán Švéd Nór Fín Estónec Lotyš Litovec Gruzínec Armén Azerbajdžanec Kazach
        Uzbek Mongol Američan Kanaďan Mexičan Kubánec Brazílčan Argentínčan Austrálčan Afričan Ázijčan Európan Černoch Beloch
        Mulat Eskimák Indián Riman Rusín Sloven Rakúšan Švajčiar Nigérijčan Somálčan Etiópčan Sudánec Ghančan Thajčan
        Filipínec Goral Žilinčan Bratislavčan Košičan Pražan
        Kresťan Katolík Protestant Evanjelik Luterán Kalvín Pravoslávny Gréckokatolík Moslim Mohamedán Budhista Hinduista
        Ateista Agnostik Mormón Jehovista Baptista Adventista Husita Jezuita Františkán Pohan Kacír Sionista Islamista Salafista
        Komunista Socialista Fašista Nacista Neonacista Liberál Konzervatívec Demokrat Republikán Anarchista Nacionalista
        Extrémista Populista Boľševik Stalinista Marxista Ľavičiar Pravičiar Feminista Terorista Rasista Antisemita Sociálny
        Homosexuál Gej Transsexuál Transvestita Bisexuál Heterosexuál
        Utečenec Migrant Imigrant Azylant Cudzinec Bezdomovec Invalid Dôchodca Alkoholik Narkoman Feťák Väzeň""",
    "cz": """Žid Rom Cikán Slovák Čech Moravan Slezan Maďar Němec Rus Ukrajinec Bělorus Polák Rakušan Turek Kurd Arab Vietnamec
        Číňan Japonec Korejec Ind Pákistánec Afghánec Syřan Iráčan Íránec Izraelec Palestinec Egypťan Maročan Alžířan
        Tunisan Albánec Srb Chorvat Bosňák Slovinec Makedonec Bulhar Rumun Řek Ital Španěl Portugalec Francouz Belgičan
        Holanďan Nizozemec Angličan Brit Skot Ir Velšan Dán Švéd Nor Fin Estonec Lotyš Litevec Gruzínec Armén Ázerbájdžánec Kazach
        Uzbek Mongol Američan Kanaďan Mexičan Kubánec Brazilec Argentinec Australan Afričan Asiat Evropan Černoch Běloch
        Mulat Eskymák Indián Říman Rusín Slovan Švýcar Nigerijec Somálec Etiopan Súdánec Ghaňan Thajec Filipínec Germán Kelt
        Pražan Brňan Ostravan Plzeňan
        Křesťan Katolík Protestant Evangelík Luterán Kalvinista Pravoslavný Muslim Mohamedán Buddhista Hinduista
        Ateista Agnostik Mormon Jehovista Baptista Adventista Husita Jezuita Františkán Pohan Kacíř Sionista Islamista Salafista
        Komunista Socialista Fašista Nacista Neonacista Liberál Konzervativec Demokrat Republikán Anarchista Nacionalista
        Extremista Populista Bolševik Stalinista Marxista Levičák Pravičák Feminista Terorista Rasista Antisemita Pirát
        Homosexuál Gay Transsexuál Transvestita Bisexuál Heterosexuál
        Uprchlík Migrant Imigrant Azylant Cizinec Bezdomovec Invalida Důchodce Alkoholik Narkoman Feťák Vězeň""",
}
# Feminine and other words that the endings do not give.
MORE = {
    "sk": """židovka židovky cigánka cigánky slovenka češka nemka ruska ukrajinka poľka maďarka rómka vietnamka turkyňa grékyňa
        francúzka talianka angličanka arabka černoška moslimka kresťanka katolíčka komunistka lesba lesby lesieb lesbička lesbičky
        gejovia gejov gejom židia rómovia arabi černosi česi nemci turci poliaci slováci gréci maďari vlasi
        utečenci migranti cudzinci bezdomovci dôchodcovia dôchodkyňa židov čechov čechoch romák žido židák cigoš""",
    "cz": """židovka židovky cikánka cikánky slovenka češka němka ruska ukrajinka polka maďarka romka vietnamka turkyně řekyně
        francouzka italka angličanka arabka černoška muslimka křesťanka katolička komunistka lesba lesby lesbička lesbičky
        gayové gayů židé židy romové arabové černoši češi němci turci poláci slováci řekové maďaři italové vlaši
        uprchlíci migranti cizinci bezdomovci důchodci důchodkyně žiďák cigán cigáni cigánka cikorka starostové starostů""",
}
ENDINGS = {
    "sk": "a ovi om e i ia ovia ov och mi ami ka ky ke ku kou iek kam kach kami",
    "cz": "a ovi u em e i é ové ů ům y ích ech ka ky ce ku kou ek kám kách kami",
}
# "České správy sociálního zabezpečení", "Súdny dvor": how an office or a dish begins. Without the ending.
ADJECTIVES = {
    "sk": """slovensk česk moravsk sliezsk nemeck poľsk maďarsk uhorsk rakúsk rusk ukrajinsk tureck francúzsk anglick americk taliansk
        španielsk gréck rímsk viedensk pražsk bratislavsk košick žilinsk európsk svetov židovsk cigánsk rómsk kresťansk katolíck
        súdn horsk celkov rámcov ročn hlavn štátn krajsk okresn obecn mestsk národn najvyšš verejn sociáln zdravotn finančn daňov zákonn odborn
        coln studen""",
    "cz": """slovensk česk moravsk slezsk německ polsk maďarsk uhersk rakousk rusk ukrajinsk tureck francouzsk anglick americk italsk
        španělsk řeck římsk vídeňsk pražsk brněnsk ostravsk plzeňsk evropsk světov židovsk cikánsk romsk křesťansk katolick
        soudn horsk celkov rámcov ročn hlavn státn krajsk okresn obecn městsk národn nejvyšš veřejn sociáln zdravotn finančn daňov zákonn odborn
        celn studen""",
}
ADJECTIVE_ENDINGS = {"sk": "y a e i eho emu ej om ym ou u ych ymi", "cz": "y a e i eho emu ho mu em ym im ou ych ich ymi imi"}
# Surnames too, but a town first.
CITIES = {"sk": "praha prahy prahe prahu brno brna brne", "cz": "praha prahy praze prahu brno brna brne ostrava ostravy opava opavy bratislava"}
COUNTRIES = {
    "sk": "rusk nemeck rakúsk francúzsk taliansk španielsk poľsk maďarsk česk slovensk tureck gréck švajčiarsk švédsk nórsk dánsk fínsk "
          "holandsk belgick chorvátsk srbsk slovinsk rumunsk bulharsk írsk škótsk portugalsk japonsk albánsk estónsk lotyšsk macedónsk mongolsk egyptsk",
    "cz": "rusk německ rakousk španělsk polsk maďarsk česk slovensk tureck řeck švýcarsk švédsk norsk dánsk finsk "
          "nizozemsk holandsk chorvatsk srbsk slovinsk rumunsk bulharsk irsk skotsk portugalsk japonsk estonsk lotyšsk mongolsk",
}
# Said of people, never their name. Forms are made as for GROUPS.
INSULTS = {
    "sk": """debil idiot kretén magor blázon hlupák chuj kokot sviniar hajzel buzerant buzík teplouš pedofil zlodej podvodník vrah lúzer
        autista schizofrenik epileptik diabetik mrzák psychopat paranoik neurotik hysterik imbecil trkvas tupec sráč smrad bastard gauner
        astmatik leukemik anorektik bulimik vozičkár ožran opilec grázel úchyl lenivec mizerák buran vidlák""",
    "cz": """debil idiot kretén magor blázen hlupák čurák kokot hajzl buzerant buzík teplouš pedofil zloděj podvodník vrah lůzr
        autista schizofrenik epileptik diabetik mrzák psychopat paranoik neurotik hysterik imbecil tupec sráč smrad bastard gauner vůl blbec
        astmatik leukemik anorektik bulimik vozíčkář ožrala opilec grázl úchyl lenoch mizera krysa buran vidlák kašpar rákosník lach brňák kazatel prorok""",
}
INSULTS_MORE = {
    "sk": """debilka idiotka kreténka suka suky suku sviňa svine sviňu kurva kurvy kurvu kurvou prostitútka prostitútky prostitútku pobehlica štetka
        krava kravy kravu schizofrenička epileptička diabetička autistka alkoholička narkomanka feťáčka zlodejka hajzli idioti debili kokoti piča piče
        hovädo špina tehotná hluchý hluchá slepý slepá chromý chromá koktavý kulhavý postihnutý postihnutá pravoslávna onkologická""",
    "cz": """debilka idiotka kráva krávy krávo krávu svině děvka děvky děvku kurva kurvy kurvu kurvou prostitutka prostitutky prostitutku štětka
        schizofrenička epileptička diabetička autistka alkoholička narkomanka feťačka zlodějka hajzlové idioti debilové kokoti čubka píča píče
        hovado špína těhotná hluchý hluchá slepý slepá chromý chromá koktavý koktavá kulhavý kulhavá postižený postižená pravoslavná onkologická""",
}
# Illnesses, laws and prizes called after somebody: "Alzheimerova choroba".
EPONYMS = "bellov basedowov avogadrov alzheimerov parkinsonov crohnov downov aspergerov tourettov huntingtonov hodgkinov pulitzerov nobelov richterov mendelov ohmov newtonov einsteinov pytagorov pythagorov archimedov murphyho"
# Before a name: "suseda Hruška", "Žiačka Laura".
ROLES = {
    "sk": """mamička mamka ocko otecko babka babička babke dedko dedo starký starká strýko strýc ujo tetka teta tety sesternica bratranec vnuk vnučka
        kamarát kamaráta kamarátka kamarátky kamarátku priateľ priateľa priateľka priateľky priateľku sestrička sestričky žiak žiaka žiačka žiačky študent študenta študentka študentky
        učiteľ učiteľa učiteľovi učiteľka učiteľky učiteľke učiteľku doktor doktora doktorka doktorky doktorke doktorku profesor profesora profesorka
        sused suseda susedovi susedka susedky susedu kolegu kolegovi kolegom kolegyne kolegyňu kolegyni tréner trénera trénerka šéf šéfa šéfka majster majstra zubár zubárka upratovačka krstný krstná súrodenci""",
    "cz": """maminka maminky mamka tatínek tatínka táta táty babička babičky babi dědeček děda dědy strejda strejdy strýc strýce teta tety sestřenice bratranec vnuk vnučka
        kamarád kamaráda kamarádka kamarádky kamarádku přítel přítele přítelkyně sestřička sestřičky žák žáka žačka žákyně student studenta studentka studentky
        učitel učitele učiteli učitelka učitelky učitelce učitelku doktor doktora doktorem doktorka doktorky doktorce doktorku profesor profesora profesorka
        soused souseda sousedovi sousedka sousedky sousedce kolegu kolegovi kolegou kolegyni trenér trenéra trenérka šéf šéfa šéfka mistr mistra zubař zubařka lektor lektorka inspektor inspektora sourozenci""",
}
# First names of the register that the texts also use as words, too seldom to matter: "Martina prišla".
CLEAR = {
    "sk": """agata annou aurora doru evou gaspar ivanka janou lajos lukom lukovi martina martinom matyas michal ondrej pavlom romanu rostislav
        viktoria marine janko""",
    "cz": """annou barbory bedrich karlem karlu katerine kateriny klare klaru michaelou michalu moniku evou evu filipu janou matyas petry premysla
        romana romanu rostislav stepanka tomasi veronikou zanetu zita honza honzo honzu honzovi honzy honzou honzik""",
}
NEVER = {
    "sk": """nikto nikoho nikomu nikým niekto niekoho niekomu ktokoľvek každý všetci
        neuvedené neuvedený neuvedená neznámy neznáma neznáme neznámeho žiadny žiadna nevypĺňať nevyplnené neviem neplatí
        anonym anonymný anonymná
        boh boha bohu bohom bože bohovia pánboh hospodin ježiš ježiša ježišovi ježišom ježišu kristus krista kristovi kriste
        alah alaha budha mesiáš satan diabol diabla čert čerta anjel anjela anjeli duch ducha smrť smrti smrťou
        slnko mesiac zem mars venuša jupiter saturn urán neptún
        pondelok utorok streda štvrtok piatok sobota nedeľa vianoce vianoc vianociam veľká veľkej noc noci silvester silvestra
        európa európy európe azia ázia ázie ázii afrika afriky afrike amerika ameriky amerike austrália británia británie británii
        rusko ruska rusku ruskom ukrajina ukrajiny nemecko nemecka nemecku rakúsko rakúska rakúsku francúzsko taliansko španielsko
        poľsko poľska poľsku maďarsko maďarska maďarsku česko česka česku slovensko slovenska slovensku čína číny číne japonsko turecko
        turecka grécko izrael izraela irán irak sýria sýrie india indie kanada kanady mexiko brazília švajčiarsko švédsko nórsko dánsko
        fínsko holandsko belgicko chorvátsko chorvátska srbsko slovinsko rumunsko bulharsko zéland gaza palestína palestíny
        prezident prezidenta prezidentovi prezidentom prezidente prezidentka prezidentky minister ministra ministrovi ministrom
        ministerka ministerky premiér premiéra premiérka poslanec poslanca poslankyňa kancelár učiteľ učiteľa učiteľka učiteľky
        tréner trénera kapitán generál policajt sused suseda susedka šéf šéfa šéfka vodič kapitulácia
        vláda vlády vláde vládu vládou parlament senát koalícia opozícia ministerstvo národ štát ústava zákon
        láska lásky láske lásku láskou nenávisť pravda pravdy nádej šťastie život biblia korán koránu tóra
        dušičky mikulášska meniny menín sviatok sviatky fašiangy perník mazanec bravčové hovädzie kuracie teľacie jahňacie seno slama vápno torta
        kuchyňa kúpeľňa sála rad izba sedadlo stôl stolička slovan spartak rovinka svit
        povedz poďakuj zavolaj napíš kúp daj pošli zaprajte opýtaj spýtaj odkáž vybav pomôž pozri choď
        orava orave oravu liptov liptove spiš spiši gemer gemeri zemplín zemplíne šariš šariši turiec kysuce kysuciach horehronie fatra fatry fatre fatru fatrou dunaj dunaja dunaji váh hron tatry tatier tatrách""",
    "cz": """nikdo nikoho nikomu nikým někdo někoho někomu kdokoliv každý všichni
        neuvedeno neuvedena neuveden neznámý neznámá neznámé neznámého žádný žádná nevyplňovat nevyplněno nevím neplatí
        anonym anonymní
        bůh boha bohu bohem bože bohové pánbůh hospodin ježíš ježíše ježíši ježíšem kristus krista kristu kriste ježíšek
        alláh alláha buddha mesiáš satan ďábel ďábla čert čerta anděl anděla andělé duch ducha smrt smrti smrtí
        slunce měsíc země mars venuše jupiter saturn uran neptun
        pondělí úterý středa čtvrtek pátek sobota neděle vánoce vánoc vánocům velikonoce velikonoc silvestr silvestra
        evropa evropy evropě asie asii afrika afriky africe amerika ameriky americe austrálie británie británii
        rusko ruska rusku ruskem ukrajina ukrajiny ukrajině německo německa německu rakousko rakouska rakousku francie itálie španělsko
        polsko polska polsku maďarsko maďarska maďarsku česko česka česku slovensko slovenska slovensku čína číny číně japonsko turecko
        turecka řecko izrael izraele írán irák sýrie sýrii indie indii kanada kanady mexiko brazílie švýcarsko švédsko norsko dánsko
        finsko nizozemsko belgie chorvatsko chorvatska srbsko slovinsko rumunsko bulharsko zéland gaza palestina palestiny
        prezident prezidenta prezidentovi prezidentem prezidente prezidentka prezidentky ministr ministra ministrovi ministrem ministře
        ministryně premiér premiéra premiérka poslanec poslance poslankyně kancléř učitel učitele učitelka učitelky starosto
        řediteli trenér trenéra kapitán generál policista soused souseda sousedka šéf šéfa šéfka řidič
        vláda vlády vládě vládu vládou parlament senát koalice opozice ministerstvo národ stát ústava zákon
        láska lásky lásce lásku láskou nenávist pravda pravdy víra naděje štěstí život bible korán koránu tóra
        dušičky masopust svátek svátky jmeniny perník mazanec hovězí vepřové telecí skopové jehněčí kuřecí kuře kuřata seno sláma vápno dort
        kuchyně koupelna sál řada pokoj sedadlo stůl židle baník slovan
        řekni poděkuj popřej zavolej napiš kup dej pošli zeptej vyřiď pomoz podívej jdi
        šumava šumavě šumavu vysočina vysočině vysočinu beskydy beskyd beskydech krkonoše krkonoších vltava vltavy vltavě labe dunaj dunaje slezsko slezska slezsku haná""",
}
# Every one of these is in a name register; the cases are made in lexicon.py.
EVERYDAY = {
    "both": """rak lev býk beran kozel kozák vrabec beránek bažant havran straka sova racek kačer krahulec čáp kos drozd ježek krtek myška myšák
        kobyla kůň kapr štika sumec úhoř pstruh cvrček mravenec čmelák vosa moucha komár pavouk had žába želva srnec daněk
        jezevec veverka křeček papoušek pelikán páv kohout kohoutek slepička husa krůta ovečka kozlík telátko
        dub buk javor jasan lípa bříza borovice jedle smrk vrba topol olše habr akát kaštan jalovec trnka šípek růže fialka
        kopretina sedmikráska pivoňka tulipán karafiát konvalinka kopřiva pampeliška bodlák mech kapradina houba hřib muchomůrka
        malina jahoda borůvka ostružina rybíz angrešt hruška jablko třešeň višeň meruňka broskev švestka slíva kdoule ořech oříšek
        mrkev mrkvička petržel petrželka celer kapusta zelí květák brokolice ředkev ředkvička okurka rajče paprika cibule cibulka
        česnek pórek hrách fazole čočka brambor brambora řepa špenát salát dýně meloun pšenice žito ječmen oves kukuřice
        chléb rohlík koláč buchta bábovka vdolek houska kobliha svačina večeře oběd snídaně polévka polívka guláš řízek svíčková
        máslo sýr tvaroh smetana syrovátka mléko vejce slanina klobása jitrnice salám šunka omáčka hořčice sůl pepř cukr
        med marmeláda čokoláda bonbon pivo víno rum káva čaj limonáda voda vodička
        stůl židle křeslo skříň postel lampa koberec obraz zrcadlo okno dveře střecha komín sklep půda schody plot vrata branka
        kladivo kladívko kleště pilka pila sekera hřebík šroub vrták lopata rýč hrábě motyka kosa srp provaz řetěz
        kabát kalhoty košile sukně boty čepice klobouk rukavice šátek pásek kapsa knoflík
        hlava noha ruka oko ucho nos zub jazyk vlas vousy brada břicho srdce krev kost kůže záda loket koleno pata
        déšť bouře blesk hrom duha oblak mlha rosa led vichr slunko
        den večer ráno poledne půlnoc týden rok hodina minuta chvíle neděle
        řeka rybník jezero moře ostrov kopec údolí louka pole les háj zahrada zahrádka sad vinice cesta silnice most
        dům chalupa chaloupka zámek hrad věž kostel klášter mlýn mlýnek škola hospoda krčma město vesnice dědina náves
        auto vlak kolo loď letadlo tramvaj vůz kočár
        míč hra hračka panenka panenka loutka buben housle trubka zvon zvonek píseň
        král královna princ princezna císař šlechta rytíř pán sluha otrok popelka sněhurka honza kašpárek čaroděj
        pekař řezník kuchař číšník zahradník švec krejčí truhlář zedník malíř kominík řidič voják strážník hasič listonoš
        havíř horník sedlák chalupník pastýř myslivec rybář včelař sládek vinař hrnčíř sklenář sklář kameník
        zlatník hodinář holič lékař učitel ředitel farář kostelník kantor žák student básník písař sekretář hospodář soused
        kamarád přítel miláček drahoušek chlapec kluk holka děvče dítě mládenec stařec babka dědek vnouček dvojče
        pravda lež smích pláč radost smutek strach hlad žízeň zima teplo světlo tma krása síla moc válka mír boj vítěz
        zlato stříbro železo měď cín kámen písek hlína jíl uhlí uhlík prach popel dým oheň plamen jiskra
        peníze koruna haléř groš poklad obchod trh krám kupec obchodník bohatství chudoba škoda dluh
        otázka odpověď pokus chyba omyl pomoc náhoda osud pohádka příběh kniha knížka list papír tužka pero
        hvězda planeta nebe peklo ráj očistec
        rychlík pytel pytlík koš košík krabice láhev sklenice hrnec hrneček talíř lžíce vidlička nůž miska kotlík pánev""",
    "adjectives": """pevný pevná pevné teplý teplá teplé horký horká horké studený studená studené slabý slabá silný silná holý holá
        hladký hladká drsný ostrý ostrá tupý tupá suchý suchá vlhký živý živá mrtvý mrtvá zdravý zdravá nemocný líný pilný pilná
        chytrý hloupý hrubý hrubá jemný jemná měkký tvrdý tvrdá kulatý široký široká úzký úzká vysoký vysoká nízký nízká hluboký hluboká
        šedivý šedý šedá zrzavý růžový fialový žlutý barevný tmavý světlý jasný jasná temný prázdný plný plná celý
        smutný smutná šťastný šťastná spokojený veselá pokorný pokorná hrdý hrdá skromný skromná poctivý věrný věrná milý milá laskavý
        hodný zlý zlá krutý divoký šílený volný volná svobodný svobodná ženatý vdaná mladá stará nová malá velká dlouhá krátká
        černá bílá červená modrá zelená hnědá drahý levný levná vzácný výborný výborná dobrá špatný nejedlý sladká kyselá hořký slaná
        hladový sytý opatrný rozumný moudrý moudrá známý cizí domácí polní lesní zimní letní jarní ranní večerní noční denní
        hlavní vedlejší poslední první druhý třetí pražský moravský slezský český slovenský německý polský ruský
        maďarský vídeňský uherský rakouský turecký francouzský anglický americký italský španělský řecký římský""",
    "verbs": """dostal dostala musil kouřil chytil vyskočil přibyl zatloukal zmeškal zavřel sehnal odehnal prchal skákal
        běhal hrál hrál spal seděl stál ležel šel jel letěl plaval zpíval mluvil křičel volal psal četl kreslil maloval vařil pekl jedl pil
        kousal česal myl čistil uklidil kopal sekal řezal vrtal bouchal tlačil táhl nesl vezl hodil trefil střelil ztratil našel hledal
        zapomněl vzpomněl věděl myslel tušil netušil doufal bál vyhrál prohrál zaplatil dlužil koupal zůstal zbyl dokoupil vybíral
        doskočil vyhlídal smetal svítil zamrzla zabloudil neužil zdražil zmizel přišel odešel vyšel začal skončil přestal vydržel""",
    "sk": """rak lev baran cap vrabec bažant havran straka sova čajka káčer drozd jež krt myš kobyla kôň kapor šťuka sumec úhor pstruh
        svrček mravec čmeliak osa mucha komár pavúk had žaba srnec jazvec veverička škrečok papagáj páv kohút sliepka hus koza kozák
        dub buk javor jaseň lipa breza borovica jedľa smrek vŕba topoľ jelša hrab agát gaštan šípka ruža fialka pivónia tulipán
        karafiát konvalinka žihľava púpava bodliak mach huba dubák malina jahoda čučoriedka ríbezľa hruška jablko čerešňa višňa marhuľa
        broskyňa slivka orech oriešok mrkva petržlen zeler kapusta karfiol reďkovka uhorka rajčina paprika cibuľa cibuľka cesnak pór
        hrach fazuľa šošovica zemiak repa špenát šalát tekvica melón pšenica raž jačmeň ovos kukurica chlieb rožok koláč buchta
        desiata večera obed raňajky polievka guláš rezeň maslo syr tvaroh smotana mlieko vajce slanina klobása saláma šunka omáčka
        horčica soľ korenie cukor med lekvár čokoláda cukrík pivo víno rum káva čaj limonáda voda vodička
        stôl stolička kreslo skriňa posteľ lampa koberec obraz zrkadlo okno strecha komín pivnica schody plot brána bránka
        kladivo kliešte pílka píla sekera klinec skrutka vrták lopata rýľ hrable motyka kosa kosák povraz reťaz
        kabát nohavice košeľa sukňa topánka čiapka klobúk rukavica šatka opasok vrecko gombík
        hlava noha ruka oko ucho nos zub jazyk vlas fúzy brada brucho srdce krv kosť koža chrbát lakeť koleno päta
        dážď búrka blesk hrom dúha oblak hmla rosa ľad vánok víchor
        deň večer ráno poludnie polnoc týždeň rok hodina minúta chvíľa nedeľa
        rieka rybník jazero more ostrov kopec údolie dolina lúka pole les háj záhrada sad vinica cesta most
        dom chalupa zámok hrad veža kostol kláštor mlyn škola krčma mesto dedina
        auto vlak koleso loď lietadlo električka voz kočiar lopta hra hračka bábika bubon husle trúbka zvon zvonček pieseň
        kráľ kráľovná princ princezná cisár šľachta rytier pán sluha otrok popoluška
        pekár mäsiar kuchár čašník záhradník obuvník krajčír stolár murár maliar kominár vodič vojak strážnik hasič poštár
        baník sedliak pastier poľovník rybár včelár vinár hrnčiar sklenár kamenár debnár zlatník hodinár holič lekár učiteľ
        riaditeľ farár kostolník žiak študent básnik pisár hospodár sused kamarát priateľ miláčik chlapec dievča dieťa mládenec starec
        babka dedko vnúčik pravda lož smiech plač radosť smútok strach hlad smäd teplo svetlo tma krása sila moc vojna mier boj víťaz
        zlato striebro železo meď cín kameň piesok hlina uhlie prach popol dym oheň plameň iskra peniaze koruna poklad obchod trh
        kupec obchodník chudoba škoda dlh otázka odpoveď pokus chyba omyl pomoc náhoda osud rozprávka príbeh kniha knižka list papier
        ceruzka pero hviezda planéta nebo peklo raj rýchlik vrece kôš košík krabica fľaša pohár hrniec tanier lyžica vidlička nôž miska
        pevný pevná pevné teplý teplá teplé horúci horúca studený studená studené slabý slabá silný silná holý holá hladký hladká drsný
        ostrý ostrá tupý suchý suchá vlhký živý živá mŕtvy mŕtva zdravý zdravá chorý chorá lenivý usilovný múdry múdra hlúpy hrubý hrubá
        jemný jemná mäkký tvrdý tvrdá okrúhly široký široká úzky úzka vysoký vysoká nízky nízka hlboký hlboká sivá ryšavý ružový fialový
        žltý žltá farebný tmavý svetlý jasný jasná temný prázdny plný plná celý smutná šťastný šťastná spokojný veselá pokorný hrdý
        skromný poctivý verný verná láskavý zlý zlá krutý divoký voľný voľná slobodný slobodná ženatý vydatá mladá stará nová malá veľká
        dlhá krátka čierna biela červená modrá zelená hnedá lacný vzácny výborný výborná dobrá sladký sladká kyslý kyslá horký slaný
        opatrný rozumný známy cudzí domáci poľný lesný zimný letný jarný ranný večerný nočný denný hlavný hlavná posledný prvý druhý tretí
        pražský moravský český slovenský nemecký poľský ruský maďarský viedenský uhorský rakúsky turecký francúzsky anglický americký
        taliansky španielsky grécky rímsky
        dostal dostala musel fajčil chytil vyskočil pribudol zatĺkal vrátil zmeškal zavrel zohnal utekal skákal behal hral spal sedel
        stál ležal išiel letel plával spieval hovoril kričal písal čítal kreslil maľoval varil piekol jedol pil umyl čistil kopal rezal
        vŕtal tlačil niesol hodil trafil strelil stratil našiel hľadal zabudol vedel myslel tušil dúfal vyhral prehral zaplatil ostal
        zostal zbadal kúpil začal skončil prestal vydržal""",
}


def forms(words, code):
    """Every folded case of masculine nouns that name people. Too many are made; that does no harm."""
    out = set()
    for word in words.split():
        out.add(fold(word))
        stems = {word}
        if word[-1] in "aeéý":
            stems = {word[:-1]}
        elif word[-2:] in ("ec", "ek"):
            stems |= {word[:-2] + word[-1]}
        elif word[-2:] == "ak" or word[-2:] in ("ák", "ík", "ik"):
            stems |= {word[:-1] + "c"}
        elif word[-2:] == "ch":
            stems |= {word[:-2] + ("s" if code == "sk" else "š")}
        elif word[-2:] == "an" and code == "cz":
            stems |= {word[:-1]}
        for stem in stems:
            out |= {fold(stem + e) for e in ENDINGS[code].split()}
    return out


def groups(code):
    return forms(GROUPS[code], code) | {fold(w) for w in MORE[code].split()}


def insults(code):
    return forms(INSULTS[code], code) | {fold(w) for w in INSULTS_MORE[code].split()}


def offices(code):
    """"Krajského súdu", "České správy", "Nemecku". Beside a first name also a surname: "Anna Slovinská"."""
    adjectives = {fold(a) + e for a in ADJECTIVES[code].split() for e in ADJECTIVE_ENDINGS[code].split()}
    countries = {fold(c) + e for c in COUNTRIES[code].split() for e in ("o", "a", "u", "om", "em")}
    return adjectives | countries


def never(code):
    lands = {c + e for c in "morav cin europ evrop amerik afrik britani ukrajin syri indi kanad".split() for e in ("a", "y", "e", "i", "u", "ou")}
    lands |= {"americe", "africe"}
    eponyms = {w + e for w in EPONYMS.split() for e in ("a", "u", "y", "ej", "e", "ou", "")}
    return {fold(w) for w in NEVER[code].split()} | lands | eponyms


def roles(code):
    return {fold(w) for w in ROLES[code].split()}


def everyday(code):
    """With their accents: the cases still have to be made."""
    return (EVERYDAY["both"] + " " + EVERYDAY["adjectives"] + " " + EVERYDAY["verbs"] if code == "cz" else EVERYDAY["sk"]).split()
