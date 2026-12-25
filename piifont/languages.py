"""What differs between the Slovak and the Czech font. Words are folded: lower case, no accents."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    code: str
    dataset: str  # its code in the training data
    # identifiers
    birth_number: list[str]
    ico: list[str]
    dic: list[str]
    phone: list[str]
    account: list[str]
    document: list[str]  # identity card or passport
    born_date: list[str]
    born_gap: str
    months: list[str]
    bare_dic: bool  # a ten-digit DIČ without a country prefix
    # Words that open a person's name.
    titles: list[str]
    parties: list[str]  # people or companies: they help only a first name before an ordinary word
    born: list[str]  # any two capitalised words before these are a person: "Edon Vashi, nar. 14.02."
    intros: list[str]  # "Volám sa John Smith", "S pozdravom John Smith"
    # After these a capitalised word is a street, a place, a company or a saint.
    blocks: list[str]
    # One capitalised word after these is a company or a town; a full name is still a person.
    companies: list[str]
    firm_names: list[str]  # after these comes the name of a firm, not of a person
    after_house: list[str]  # starts of words that may follow a house number: "Hlavná 12 bytom"
    counted: list[str]  # "24 rokov", "12 bodov": the number is no house number
    legal: list[str]  # what starts "s.r.o.", "a.s."; a full stop follows
    brands: list[str]  # trade names, greetings and verbs that open a sentence: never a name here
    everyday: list[str]  # words that are also surnames: a name only next to other proof
    nicknames: list[str]  # what people call each other; no register has them
    female: tuple[str, ...]


SK = Language(
    code="sk", dataset="sk",
    birth_number=["rodne cislo", "rodnym cislom", "rodneho cisla", "rc", "r. c", "r.c", "r. c.", "r.c.",
                  "rod.c", "rod. c", "rod.c.", "rod. c."],
    ico=["ico", "ic", "identifikacne cislo", "identifikacneho cisla"],
    dic=["dic", "danove identifikacne cislo", "danoveho identifikacneho cisla", "danove cislo", "danoveho cisla", "ic dph"],
    phone=["tel", "telefon", "telefonne cislo", "telefonnom cisle", "telefonneho cisla", "telefonu",
           "telefonicky na", "volajte na", "zavolajte na", "volajte", "zavolajte", "zavolaj mi na", "tel. c", "tel.c", "mobil", "mob", "fax", "mobilne cislo", "pevna linka", "pevna", "infolinka", "infolinku", "kontakt", "ustredna", "ustredna"],
    account=["ucet", "uctu", "cislo uctu", "ucet c", "c. u", "c.u"],
    document=["obciansky preukaz", "obcianskeho preukazu", "op", "cislo op", "c. op", "pas", "pasu", "cislo pasu"],
    born_date=["nar", "narodeny", "narodena", "narodeneho", "narodenej", "narodenemu", "narodenym",
               "narodenou", "narodenia", "narodil sa", "narodila sa", "narodil som sa", "narodila som sa", "narodil", "narodila"],
    born_gap="dna",
    months="januara februara marca aprila maja juna jula augusta septembra oktobra novembra decembra".split(),
    bare_dic=True,
    titles="""pan pani pana panovi panom panou pane ing mgr judr mudr mvdr paeddr phdr rndr bc doc prof phd
        konatel konatela konatelom konatelka svedok svedkyna sudca sudcu sudcom sudkyna notar notarka advokat advokatka
        obzalovany obzalovaneho obvineny obvineneho poskodeny predseda predsednicka rod rodena rodeny meno
        priezvisko zamestnanec zamestnankyna pacient pacientka vybavuje spracoval spracovala lekar lekarka
        slecna operator operatorka manzelia manzelov rodina rodiny rodinu rodinou""".split(),
    parties="""dlznik dlznika dlznikovi dlznicka dlznicky upadca upadcu upadcovi zalobca zalobcu zalovany
        zalovaneho povinny povinneho opravneny starosta starostom starostka starostkou primator primatorom
        riaditel riaditelom riaditelka riaditelkou zastupeny zastupena zastupenim osoba menom najomca najomnik
        prenajimatel predavajuci kupujuci navrhovatel navrhovatela spravca spravcu klient klienta klientovi
        klientka klientky mama otec syn dcera brat sestra manzel manzela manzelka manzelky kolega
        kolegyna""".split(),
    born="nar narodeny narodena narodeneho narodenej narodenemu narodenym narodenou bytom".split(),
    intros="volam pozdravom".split(),
    blocks="""ulica ulici ulice ulicu ul meste mesta obci obce namestie namesti nam trieda triede cesta nabrezie
        sv svateho svatej okres okrese kraj kraji mesto obec okruzna univerzita univerzity univerzite galeria
        galerie gymnazium muzeum muzea kniznica divadlo nadacia skola skoly cast casti samospravny
        samospravneho samospravnemu samospravnym republika republiky republike republikou republic""".split(),
    companies="""spolocnost spolocnosti spolocnostou firma firmy firmou kancelaria kancelarie kancelariou
        kancelarii sud sudu sude sudom urad uradu urade uradom v vo do z zo strana strany strane stranu hnutie hnutia klub klubu kapela
        kapely skupina skupiny znacka znacky projekt projektu pivo film kniha hotel hotela penzion restauracia kaviaren
        panna panny panne pannu pannou papez papeza papezovi papezom""".split(),
    firm_names=["obchodne meno", "obchodnym menom", "obchodneho mena"],
    after_house="bytom trval byt poschod vchod mesto obec okres pred nasled zastup alebo pocho sidl adres telef datum narod kde ktor dalej blok".split(),
    counted="""rokov roky rok rocny rocna rocneho rocnej krat bodov body bod kusov kusy kus ks korun koruny eur euro eura hodin hodiny
        hodinu hod minut minuty dni dna den tyzdnov tyzdne mesiacov mesiace percent ludi osob golov litrov kg km cm mm m g l""".split(),
    legal=["s", "a", "k", "spol"],
    brands="""telekom telekomu milka skoda fabia astra clio octavia fanta persil ahoj dobry mily mila mili vazeny vazena vazeni drahy draha zdravim nazdar cau
        servus teta ujo tetka strycko kaviaren hotel restauracia penzion salon lekaren pekaren alza billa kaufland lidl
        tesco nike apple google samsung zavolal zavolala volal volala prisiel prisla odisiel odisla povedal povedala napisal
        napisala poslal poslala kupil kupila predal predala navstivil navstivila stretol stretla videl videla poznam
        pozdrav pozdravuj pozdravujem dakujem prosim kde kedy preco kto dnes vcera zajtra nas nasa vas vasa moj moja nech
       """.split(),
    everyday="""slava slavy slave slavu slavou doktor slovak slovaci cech cesi nemec nemci poliak polak madar rus turek zid bata zima leto jar jesen
        maslo syr chlieb med smutny vesely tichy hlasny zlaty zlata zelezny drevny cierny biely cerveny modry zeleny hnedy sivy
        maly velky stary mlady novy dlhy kratky tlsty rychly pomaly bohaty chudobny kral kralova papez cisar knieza grof
        kocka macka pes vlk medved lisiak zajac jelen vrana sokol orol holub slavik kohut baran koza byk kon
        ryba kapor stuka pstruh pekar kuchar mlynar kovac tesar stolar murar krajcir obuvnik rybar polovnik
        hudec kostolnik farar biskup sofia europa azia afrika boh cina
        hruska jablko slivka cibula kapusta cesnak mak hora hory les pole luka skala potok more vietor mraz""".split(),
    nicknames="""zuzka zuzko zuzku zuzky zuzi jozo joza jozko jozka jozkovi miro mira mirko mirka majka majku majo maja majko palo
        pala palko palovi peto peta petovi petka janko janka jankovi janku katka katku katky katke lucka lucku misko
        miska miskovi miso miska tono tona fero fera ferovi feri lubo luba lubovi laco laca lacovi duro duri stevo steva
        stevovi evka evku hanka hanku anicka danka danku robo roba robovi rudo ruda vlado vladovi ivka ivko betka gabika
        gabo gaba lenka lenku tomi ondro ondra ondrovi kubo kubko juro jura jurko jurovi julo jula mato matko
        maros martinko petko ferko zdeno zdena tinka simka veronka barborka vierka vierke vierku lubka lubke lubku rasto rasta rastovi riso risa gita evicka evicku rado radovi betky betku alenka alenky alenku duro dura""".split(),
    female=("ova", "ovej", "ovu", "ovou"),
)

CZ = Language(
    code="cz", dataset="cz",
    birth_number=["rodne cislo", "rodnym cislem", "rodneho cisla", "rc", "r. c", "r.c", "r. c.", "r.c."],
    ico=["ico", "ic", "identifikacni cislo", "identifikacni cislo osoby", "identifikacniho cisla"],
    dic=["dic", "danove identifikacni cislo", "danoveho identifikacniho cisla", "danove cislo", "danoveho cisla",
         "danovy identifikator"],
    account=["ucet", "uctu", "cislo uctu", "ucet c", "c. u", "c.u"],
    document=["obcansky prukaz", "obcanskeho prukazu", "op", "cislo op", "c. op", "pas", "pasu", "cislo pasu"],
    phone=["telefonnim cisle", "telefonniho cisla", "tel", "telefon", "telefonni cislo", "telefonu", "tel. c", "tel.c", "mobil", "mob", "fax", "mobilni cislo", "pevna linka", "pevna", "infolinka", "infolinku", "kontakt", "ustredna",
           "telefonicky na", "volejte na", "zavolejte na", "volejte", "zavolejte", "zavolej mi na"],
    born_date=["nar", "narozen", "narozena", "narozeny", "narozeneho", "narozene", "narozenemu", "narozenou",
               "narozeni", "narodil se", "narodila se", "narodil jsem se", "narodila jsem se", "narodil", "narodila"],
    born_gap="dne",
    months="ledna unora brezna dubna kvetna cervna cervence srpna zari rijna listopadu prosince".split(),
    bare_dic=False,
    titles="""pan pani pana panem panu pane ing mgr judr mudr mvdr paeddr phdr rndr thdr bc doc prof phd
        jednatel jednatele jednatelem jednatelka svedek svedka svedkyne soudce soudcu soudcem soudkyne soudkyni notar notare
        notarka advokat advokata advokatem advokatka advokatkou obzalovany obzalovaneho obvineny obvineneho
        poskozeny predseda predsedy predsedou predsedkyne rodena rozena jmeno prijmeni zamestnanec
        zamestnankyne pacient pacientka vyrizuje zpracoval zpracovala lekar lekarka slecna exekutor exekutora
        exekutorem exekutorka rod roz manzele manzelu rodina rodiny rodinu rodinou""".split(),
    parties="""dluznik dluznika dluznikovi dluznikem dluznice zalobce zalobcem zalobkyne zalovany zalovaneho
        zalovana povinny povinneho povinna opravneny opravneneho opravnena starosta starosty starostou
        starostka starostky primator reditel reditele reditelem reditelka zastoupeny zastoupena zastoupen
        zastoupeneho osoba jmenem najemce pronajimatel prodavajici kupujici navrhovatel spravce klient klienta
        klientka mama tata otec syn dcera bratr sestra manzel manzela manzelka manzelky kolega
        kolegyne""".split(),
    born="nar narozen narozena narozeny narozeneho narozene bytem".split(),
    intros="jmenuji jmenuju pozdravem".split(),
    blocks="""ulice ulici ul meste mesta obci obce namesti nam trida tride tr cesta nabrezi sv svateho svate
        svaty okres okrese okresu kraj kraji kraje mesto obec univerzita univerzity univerzite galerie
        gymnazium muzeum muzea knihovna divadlo nadace skola skoly cast casti republika republiky republice
        republikou republic""".split(),
    companies="""spolecnost spolecnosti firma firmy firme firmou kancelar kancelare soud soudu soude soudem
        urad uradu urade uradem v ve do z ze strana strany strane stranu hnuti klub klubu kapela kapely skupina skupiny
        znacka znacky projekt projektu pivo film kniha hotel hotelu penzion restaurace kavarna
        panna panny panne pannu pannou papez papeze papezi papezem""".split(),
    firm_names=["obchodni jmeno", "obchodnim jmenem", "obchodniho jmena"],
    after_house="bytem trval byt patro poschod vchod mesto obec okres pred nasled zastoup nebo sidl adres telef datum naroz kde kter dale blok".split(),
    counted="""let roku roky rok rocni rocniho krat bodu body bod kusu kusy kus ks korun koruny kc eur euro eura hodin hodiny
        hodinu hod minut minuty dni dnu dny den tydnu tydny mesicu mesice procent lidi osob golu litru kg km cm mm m g l""".split(),
    legal=["s", "a", "k", "spol", "z. s", "z.s", "v. o", "v.o", "o. p", "o.p"],
    brands="""telekom telekomu milka skoda fabia astra clio octavia fanta persil ahoj dobry mily mila mili vazeny vazena vazeni drahy draha zdravim nazdar cau
        servus teta stryc strejda kavarna hotel restaurace penzion salon lekarna pekarna alza billa kaufland lidl
        tesco nike apple google chrome samsung metro zavolal zavolala volal volala prisel prisla odesel odesla rekl rekla napsal
        napsala poslal poslala koupil koupila prodal prodala navstivil navstivila potkal potkala videl videla znam
        pozdrav pozdravuj dekuji dekuju prosim kde kdy proc kdo dnes vcera zitra nas nase vas vase muj moje at
        cestuji jedu jdu bydlim mam jsem hezky hezke pekny pekne krasny
        morava moravy slezsko""".split(),
    everyday="""doktor slovak cech cesi nemec polak madar rus turek zid bata zima leto jaro podzim maslo syr chleb med smutny
        vesely tichy hlasity zlaty zlata zelezny cerny bily cerveny modry zeleny hnedy sedy maly velky stary mlady novy
        dlouhy kratky tlusty rychly pomaly bohaty chudy sladky horky slany kysely studeny suchy mokry kral kralova papez cisar
        knize hrabe kocka pes vlk medved liska zajic jelen vrana sokol orel holub slavik kohout beran koza byk kun ryba
        kapr stika pstruh pekar kuchar mlynar kovar tesar truhlar zednik krejci svec rybar myslivec
        farar biskup kostelnik rohlik kolac hruska jablko svestka cibule zeli cesnek mak hora les pole louka
        skala potok more vitr mraz snih prazsky brnensky pisek kolin tabor beroun krumlov zizkov zizkove
        kolina tabora berouna krumlova buh knedlik pivo vino duben kveten cerven zari rijen listopad prosinec streda
        ctvrtek patek sobota nedele pondeli utery""".split(),
    nicknames="""pepa pepik pepo honza honzo honzu honzovi jenda jirka jirko jirku mirek mirka mirku vasek vasku lojza franta frantu
        katka katko katku lucka lucko lucce lucku verca verco verunka zuzka zuzko zuzce zuzku tonda tondu standa stando
        zdenda ondra ondro ondru kuba kubo kubu tomik misa miso misu hanka hanko hance hanku anicka anicko jarda jardo jardu
        luba martinka pavlinka terka terko terku bara baro baru baruska majka evicka lenka lenko lence lenku radka
        petra peta peto kacka kacko alca lada ladka marketka natalka natalku adelka adelku anicku standy standu standovi radku viktorka terkou""".split(),
    female=("ova", "ove", "ovou"),
)

LANGUAGES = {"sk": SK, "cz": CZ}
