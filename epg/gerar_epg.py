# Gera o guia (EPG) da lista canais.m3u8 juntando fontes gratuitas.
# Publicado todo dia pela tarefa .github/workflows/epg.yml no ramo "epg".
import gzip, html, io, json, lzma, os, re, sys, time, unicodedata, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

G = "https://raw.githubusercontent.com/"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titulos  # limpeza dos titulos
import reforco  # evita buracos na grade

FONTES = {
    "R": G + "rootcoder/epgtv/main/guide.xml.gz",
    "M": G + "LITUATUI/M3UPT/main/EPG/epg-mitv-br.xml.xz",
    "P": G + "LITUATUI/M3UPT/main/EPG/epg-m3upt.xml.gz",
    "V": G + "LITUATUI/M3UPT/main/EPG/epg-vivoplay-br.xml.xz",
    "C": G + "limaalef/BrazilTVEPG/main/claro.xml",
    "L": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_BR.xml",
    "T": G + "matthuisman/i.mjh.nz/master/PlutoTV/all.xml.gz",
    "K": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_KR.xml",
    "I": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_IN.xml",
    "J": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_JP.xml",
    "S": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_SG.xml",
    "G": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_GB.xml",
    "U": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_US.xml",
    "N": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_AU.xml",
    "D": G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_MX.xml",
    "X": G + "BuddyChewChew/xumo-playlist-generator/main/playlists/xumo_epg.xml.gz",
    "A": G + "matthuisman/i.mjh.nz/master/au/Sydney/epg.xml.gz",
}
# Fontes extras, usadas so para quem ficou sem grade: casa pelo nome do canal dentro do mesmo pais.
MJ = G + "matthuisman/i.mjh.nz/master/"
LG = G + "BuddyChewChew/lg-playlist-generator/main/LG_Channels_EPG_output/LG_Channels_%s.xml"
SH = "https://epgshare01.online/epgshare01/epg_ripper_%s.xml.gz"
TK = G + "acidjesuz/EPGTalk/master/%s_guide.xml.gz"
PAISES = """EUA us US US2|GBR gb GB UK1|CAN ca CA CA2|AUS au AU AU1|NZL nz NZ NZ1|MEX mx MX MX1|ESP es ES ES1|FRA fr FR FR1
ITA it IT IT1|ALE de DE DE1|AUT at AT AT1|SUI ch CH CH1|ARG - AR AR1|CHI - CL CL1|COL - CO CO1|PER - PE PE1|POR - PT PT1|BEL - BE BE2
HOL - NL NL1|POL - PL PL1|SUE - SE SE1|NOR - NO NO1|DIN - DK DK1|FIN - FI FI1|IRL - IE IE1|IND in IN IN1 IN2 IN4|COR kr KR KR1|JAP - JP JP1
EAU - AE AE1|SGP - SG SG1|TUR - - TR1 TR3|GRE - - GR1|ROM - - RO1 RO2|HUN - - HU1|TCH - - CZ1|ESL - - SK1|SER - - RS1|CRO - - HR1|BIH - - BA1
BUL - - BG1|ALB - - AL1|MKD - - MK1|UCR - - UA1|RUS - - RU1|ISR - - IL1|EGI - - EG1|SAU - - SA1 SA2|LIB - - LB1|CAT - - QA1|INA - - ID1
TAI - - TH1|FIL - - PH1 PH2|VIE - - VN1|PAQ - - PK1|NIG - - NG1|RSA - - ZA1|MLT - - MT1|CHP - - CY1|LIT - - LT1|LET - - LV1|EST - - EE1
CRC - - CR1|DOM - - DO1|EQU - - EC1|URU - - UY1|PAN - - PA1|HON - - HN1|SLV - - SV1|PAR - - PY1|VEN - - VE1|BOL - - BO1|HKG - - HK1|TWN - - TW1|CHN - - CN1
BRA - - BR1 BR2"""
# nome na lista = fonte:codigo da fonte (o primeiro com programacao vale)
# canais de um programa so (24 horas) que ficam em outros grupos
VOD = re.compile(r"(Alienígenas do Passado|A Beleza Secreta dos Animais|60 Dias Infiltrados na Prisão|Aeroporto: .*|Operação Fronteira.*|Febre do Ouro|Teletubbies|Cocoricó)$")
MAPA = """
Sesc TV=M:SESCTV.br@SD
TV Senado=M:TVSenado.br@SD C:TV Senado
Rede CNT=M:br#cnt R:CNT C:CNT HD
TV Justiça=M:TVJustica.br@SD C:TV Justica
TV Brasil Internacional=P:TVBrasilInternacional.br
Tennis TV=G:tennistv_ttvc_GB
Rally TV - EUA=G:FREQ1281-GB
WildEarth=U:wildearthus_wildearthus_US X:99991628
Love Nature=X:99991398 U:bamlovenatureenglish_bamloveeng_US
NatureTime - Nova Zelândia=N:naturetimeapac_lnrau_AU
Waterbear - Holanda=G:waterbear_watbr_GB
Waterbear - Suécia=G:waterbear_watbr_GB
Toon Goggles en Español - EUA=D:tgtg6000266201_LATAM
Speedvision - EUA=X:99951268
QwestTV - EUA=G:qwesttv_qwjazuk_GB
Bark TV - EUA=X:99951409
Nine - Austrália=A:mjh-channel-9-nsw
ABC Me - Austrália=A:mjh-abc-me
Arirang - Coreia do Sul=J:arirang_arirng_JP
YTN - Coreia do Sul=J:ytn_amg01614c1_jp
Yonhap News TV - Coreia do Sul=K:kr_yhnew_live_260904
Yonhap Economy TV - Coreia do Sul=K:kr_yheconomy_live_260825
Maeil Business TV - Coreia do Sul=K:kr_mbnmoney_live_260904
Korea Economic TV - Coreia do Sul=K:kr_wowtv_live_260904
MTN - Coreia do Sul=K:kr_moneytoday_live_260904
CGTN Global Biz - China=S:cgtnglobalbiz_cgtnglb_SG
NDTV - Índia=I:ndtv24x7_ndtv24x7_IN
Republic TV - Índia=I:republictv_republictv_IN
India Today - Índia=I:indiatoday_indiatodayin_IN
NDTV India - Índia=I:ndtvinda_ndtvindia_IN
India TV News - Índia=I:indiatvlive_inliv_IN
Republic Bharat - Índia=I:republicbharat_republicbharat_IN
News24 - Índia=I:news24
Times Now Navbharat - Índia=I:timesnownavbharatlg_amg00790c1_in
Sakshi TV - Índia=I:sakshi-tv
News Tamil 24x7 - Índia=I:news-tamil-24x7
News Malayalam - Índia=I:news-malayalam
Republic Bangla - Índia=I:rbangla_rpbngl_IN
Kolkata TV - Índia=I:kolkata-tv
Republic Kannada - Índia=I:republickannada_repkan_IN
Odisha TV - Índia=I:odishatv_odishatv_IN
Zee Telugu News - Índia=I:zeetelugu_amg02481c9_in
Black Combat - Coreia do Sul=K:kr-k20_corp_blackcombat_1
K-Star Golf - Coreia do Sul=L:newid_172
Pickleball Now - EUA=I:pickleballnowlg_amg00790c3_in
New KMovies - Coreia do Sul=L:newid_012
Kung Fu Action - EUA=I:kung fu action
Tolly TV - Índia=I:tolly-tv
Thalaa TV - Índia=I:thalaa-tv
Pitaara - Índia=I:Pitaara
tvN Reply - Coreia do Sul=K:kr-cj_enm_kr_channel_6
tvN Hospital Playlist - Coreia do Sul=K:kr-cj_enm_kr_channel_7
tvN Three Meals a Day - Coreia do Sul=K:kr-cj_enm_kr_channel_1
tvN House on Wheels - Coreia do Sul=K:kr-cj_enm_kr_channel_2
tvN Genius Paik - Coreia do Sul=K:kr-cj_enm_kr_channel_3
tvN Fresh Off the Sea - Coreia do Sul=K:kr-cj_enm_kr_channel_10
My ID is Gangnam Beauty - Coreia do Sul=L:newid_208
Friendly Rivalry - Coreia do Sul=L:newid_209
I Am Solo - Coreia do Sul=S:newid_103
Weekly Idol - Coreia do Sul=L:newid_038
Epic TV - Índia=I:Epic-tv
Zee Kannada - Índia=I:zeekannada_amg02481c10_in
Tarang TV - Índia=I:Tarang TV
Pitaara Comedy - Índia=I:Pitaaracomedy
China Travel - China=S:cgtnchinatravel_cgtnct_SG
Discovering China - China=S:cgtndiscoverychina_cgtndc_SG
tvN World History - Coreia do Sul=K:kr-cj_enm_kr_channel_4
TravelON - Coreia do Sul=J:jp-k20_corp_travelon_1
DocuBay - Índia=I:Docubay
History TV18 - Índia=I:historytvhdhindi_amg30820c3_in
Epic Kids - Índia=I:Epic-kids
KidDo+ - Índia=I:kiddo-eng
@K-Music - Coreia do Sul=J:newid_194
YG TV - Coreia do Sul=L:newid_005
Mubeat - Coreia do Sul=L:newid_004
Essential - Coreia do Sul=J:newid_246
K-Vibe - Coreia do Sul=L:kvibe_amg30822c1_br
9X Jhakaas - Índia=I:9xjhakkas_9xjhakkas_IN
9X Tashan - Índia=I:9xtashan_9xtashan_IN
Epic Music - Índia=I:Epic-music
Saga Music - Índia=I:sagamusic_samhar_IN
Divya - Índia=I:Divya
Divya Bhajan - Índia=I:DivyaBhajan
We Play - Coreia do Sul=L:newid_041
TrendON - Coreia do Sul=J:jp-k20_corp_trendon_1
FoodON - Coreia do Sul=J:jp-k20_corp_foodon_1
GameON - Coreia do Sul=K:kr-k20_corp_gameonenglish_1
A-Play - Coreia do Sul=K:kr-k20_corp_aplay_1
Channel Fullmoon - Coreia do Sul=K:kr-cj_enm_kr_channel_5
New KFood - Coreia do Sul=L:newid_002
K-ASMR - Coreia do Sul=J:newid_263
Punjabi Shorts - Índia=I:Punjabi Shorts
Veja+ TV=L:gpavj6000000012
Canal GOAT=L:cnggo6000000012_BR
Desimpedidos=L:br-offgrid_creative_plus_content_llc_desimpedidos_1
GPTV=L:br-offgrid_creative_plus_content_llc_gptv_1
Acelerados=L:br-offgrid_creative_plus_content_llc_acelerados_1
Fuel TV=L:fueltvbr_fuelbr_BR
People Are Awesome=L:br-jukin_peopleareawesome_international_4
Glory Kickboxing=L:br-glorykickboxing_glorykickboxing_1
World Billiards TV=L:newid_003
Runtime=Y:66998d1f7888888799f31d27
Runtime Romance=Y:6683f50ccd6f1d3940941145
Runtime Ação=Y:6683f942cd6f1d3940941149
Runtime Comédia=Y:6683f82dcd6f1d3940941147
Runtime Crime=Y:6683f650702b9db9f8177250
Runtime Família=Y:6683e1bccd6f1d3940941143
Sony One Cinema=L:br-spt_sonyoneclassicas_1
Xumo Filmes Grátis=L:99992307
Dark Matter TV Brasil=L:99992147
Spark TV Luz e Amor=L:br-candlelightmedia_sparklightlove_3
Sessão Trash=L:sessaotrash_amg00711c11_br
Filmelier TV Vida Real=L:filmeliertvvidareal_fmvirl_BR
Filmelier TV Esperança=L:filmeliertvesperana_espca_BR
Filmelier TV Paixão=L:filmeliertvpaixo_paixao_BR
Adrenalina Pura TV Terror=L:adrenalinapuratvhalloween_tvapt_BR
The Chosen=L:thechosen_lgtcheng_BR
Malhação Fast=L:malhao_mhlaco_BR
Sony One Emoções=L:br-spt_sonyoneemocoes_1
Heartland=L:heartland_amg00353c45_br
FilmRise Séries Gratuitas=L:99992531 Y:65e9d0ad8fe4ef7053c3c86c
Wedo TV Pele Selvagem=L:wedotvamorpielsalvajepor_wapispor_BR
Misty=L:newid_233
Romcom K-Drama=L:newid_232
Minha Vênus=L:newid_205
Herdeiros=L:newid_207
Where Stars Land=L:newid_206
Fatos Desconhecidos=L:br-offgrid_creative_plus_content_llc_fatosdesconhecidos_1
Weather Spy=L:br-jukin_weatherspy_4
Stingray Naturescape=L:StingrayA003
ZenLife by Stingray=L:StingrayZEN-001
Sato+=L:stosb6000000066_BR
D.P.A. Fast=L:dpa_dpa_BR
Winx Club TV=L:winxclubtv_amg27847c1_br
Baby Einstein=L:99992129
Cocobi=L:newid_104
Kongsuni=L:newid_105
Tobot=L:newid_106
Robocar Poli=L:newid_230
Qello Concerts=L:StingrayQELLO002
Qwest TV=L:qwestjazzbr_qwjazbr_BR
New KPop=L:wnew-br-newidco_newkid_1
SMTown=L:newid_381_BR
Show Champion=L:newid_037
Trace Brasil=L:tracebrasil_tracebrazucabr_BR
Stingray Hinos de Futebol=L:Stingray347ADS-PT
Stingray Pop Adult=L:Stingray104ADS
Stingray Hip Hop=L:Stingray133ADS
Stingray Today's Latin Pop=L:Stingray190ADS
Stingray Hit List=L:Stingray107ADS
Stingray Remember the 80's=L:Stingray128ADS
SBT News=L:sbtnews_sbtnews_BR
CNN Brasil Money=L:cnnmoney_cnnmoney_BR
Metrópoles TV=L:metropoles_metpo_BR
AuriVerde Brasil=L:avbau6000000012_BR
Superfinanças=L:spfrf6000000012_BR
Kwai=L:kwakw6000000012_BR
DiaTV=L:diatv_amg19706c1eng_BR
Podpah TV=L:br-offgrid_creative_plus_content_llc_podpah_1
TV Flow=L:gpfgr6000000021
Manual do Mundo=L:br-offgrid_creative_plus_content_llc_manualdomundo_1
Canal Like=L:cnlli6000000009
Receitas Fast=L:receitasfast_recita_BR
Travel Plus=L:trava6000000014_BR
BR IN TV=L:brintv_brintv_BR
WhE Play=L:br-offgrid_creative_plus_content_llc_wheplay_1
TVPS=L:tvps_tvps_BR
Fit Dance=L:br-offgrid_creative_plus_content_llc_fitdance_1
Ubisoft TV Brasil=L:ublut6000000114_BR
Good Game=L:br-offgrid_creative_plus_content_llc_goodgame_1
BandNews FM | SP=L:bandnewsfm_bndnws_BR
Cazé TV=L:cazetv3_cazliv_BR
TV PANTANAL - MT=M:br#tv-pantanal
TV SÃO LUIS - MA=M:br#tv-s-o-luis
TVE RS=M:TVERS.br@SD
TV BRASIL | TVE - RS=M:TVERS.br@SD
SYFY=M:SyfyLatinAmerica.us@Brazil
BOOMERANG=M:br#boomerang-hd
ZOOMOO=M:br#zoomoo-hd
TV FELIZ - RN=M:br#tv-feliz-hd
GLOBO=M:TVGloboSaoPaulo.br@SD R:GLOBOSP R:GLOBORJ
TV OESTE - BA=M:TVBahia.br@HD M:br#tv-bahia-hd R:GLOBORJ
TV SANTA CRUZ - BA=M:TVSantaCruz.br@SD M:TVBahia.br@HD R:GLOBORJ
TV SUBAÉ - BA=M:TVBahia.br@HD M:br#tv-bahia-hd R:GLOBORJ
TV SÃO FRANCISCO - BA=M:TVBahia.br@HD M:br#tv-bahia-hd R:GLOBORJ
INTER TV DOS VALES - MG=M:InterTVGrandeMinas.br@SD R:GLOBORJ
TV INTEGRAÇÃO JUIZ DE FORA - MG=M:br#globo-belo-horizonte R:GLOBORJ
TV GAZETA VITÓRIA - ES=M:br#tv-gazeta-hd R:GLOBORJ
TV GAZETA SUL - ES=M:br#tv-gazeta-sul M:br#tv-gazeta-hd R:GLOBORJ
TV BAHIA - BA=M:TVBahia.br@HD M:br#tv-bahia-hd R:GLOBORJ
TV GAZETA DE ALAGOAS - AL=M:br#tv-gazeta-de-alagoas M:br#tv-gazeta-alagoas-hd R:GLOBORJ
TV VERDES MARES - CE=M:TVVerdesMares.br@SD R:GLOBORJ
TV MIRANTE SÃO LUÍS - MA=M:br#tv-mirante-s-o-luis R:GLOBORJ
TV CABO BRANCO - PB=M:TVCaboBranco.br@SD R:GLOBORJ
TV GRANDE RIO - PE=M:br#tv-grande-rio M:TVGloboNordeste.br@SD R:GLOBORJ
TV GLOBO PERNAMBUCO - PE=M:TVGloboNordeste.br@SD M:br#globo-recife R:GLOBORJ
GLOBO TV CLUBE - PI=M:br#rede-globo-teresina R:GLOBORJ
TV SERGIPE - SE=M:TVSergipe.br@SD M:br#rede-globo-aracaju R:GLOBORJ
TV GLOBO BRASÍLIA - DF=M:TVGloboBrasilia.br@SD R:GLOBORJ
TV ANHANGUERA - GO=M:TVAnhangueraGoiania.br@SD M:br#globo-anhanguera R:GLOBORJ
TV ANHANGUERA CATALÃO - GO=M:TVAnhangueraGoiania.br@SD M:br#globo-anhanguera R:GLOBORJ
TV ANHANGUERA PALMAS - TO=M:br#tv-anhanguera-palmas R:GLOBORJ
TV CENTRO AMÉRICA - MT=M:TVCentroAmericaCuiaba.br@SD M:br#tv-centro-america-cuiaba-hd
TV MORENA - MS=M:br#tv-morena M:br#tv-morena-hd
REDE AMAZÔNICA RIO BRANCO - AC=M:br#rede-amazonica-rio-branco
REDE AMAZÔNICA MACAPÁ - AP=M:TVAmapa.br@SD R:GLOBORJ
REDE AMAZÔNICA PARINTINS - AM=M:RedeAmazonicaManaus.br@SD M:RedeAmazonica.br@SD
REDE AMAZÔNICA ARIQUEMES - RO=M:TVRondonia.br@SD M:br#tv-rondonia-hd
REDE AMAZÔNICA PORTO VELHO - RO=M:TVRondonia.br@SD M:br#tv-rondonia-hd
TV LIBERAL BELÉM - PA=M:TVLiberal.br@SD M:br#tv-liberal R:GLOBORJ
TV GLOBO - SP=M:TVGloboSaoPaulo.br@SD R:GLOBOSP R:GLOBORJ
TV TEM BAURU - SP=M:br#globo-tv-tem-bauru M:TVGloboSaoPaulo.br@SD R:GLOBORJ
TV TEM SOROCABA - SP=M:br#tv-tem-sorocaba-1 M:br#tv-tem-sorocaba-hd M:TVGloboSaoPaulo.br@SD R:GLOBORJ
TV TRIBUNA - SP=M:br#globo-tv-tribuna M:TVGloboSaoPaulo.br@SD R:GLOBORJ
TV VANGUARDA TAUBATÉ - SP=M:br#globo-tv-vanguarda M:br#tv-vanguarda-hd M:TVGloboSaoPaulo.br@SD R:GLOBORJ
TV FRONTEIRA PAULISTA - SP=M:br#tv-fronteira M:TVGloboSaoPaulo.br@SD R:GLOBORJ
TV TEM SJRP - SP=M:TVGloboSaoPaulo.br@SD R:GLOBORJ
EPTV CAMPINAS - SP=M:TVGloboSaoPaulo.br@SD R:GLOBORJ
EPTV CENTRAL - SP=M:TVGloboSaoPaulo.br@SD R:GLOBORJ
EPTV RIBEIRÃO PRETO - SP=M:TVGloboSaoPaulo.br@SD R:GLOBORJ
TV GLOBO - RJ=M:TVGloboRiodeJaneiro.br@SD R:GLOBORJ
TV RIO SUL - RJ=M:TVRioSul.br@SD R:GLOBORJ
INTERTV ALTO LITORAL - RJ=M:InterTVAltoLitoral.br@SD R:GLOBORJ
INTERTV CABUGI - RN=M:InterTVCabugi.br@SD R:GLOBORJ
INTER TV GRANDE MINAS - MG=M:InterTVGrandeMinas.br@SD R:GLOBORJ
TV GLOBO MINAS - MG=M:br#globo-belo-horizonte R:GLOBORJ
TV INTEGRAÇÃO UBERLÂNDIA - MG=M:br#tv-integrac-o-uberlandia-hd M:br#globo-belo-horizonte R:GLOBORJ
TV INTEGRAÇÃO ARAXÁ - MG=M:br#tv-integrac-o-araxa M:br#globo-belo-horizonte R:GLOBORJ
RPC TV PONTA GROSSA - PR=M:RPCTVPontaGrossa.br@SD R:GLOBORJ
RPC FOZ DO IGUAÇU - PR=M:RPCTVFozdoIguacu.br@SD R:GLOBORJ
RPC PARANAVAI - PR=M:RPCTVParanavai.br@SD R:GLOBORJ
RPC CURITIBA - PR=M:RPCTVCuritiba.br@SD R:GLOBORJ
NSC TV CHAPECÓ - SC=M:NSCTVChapeco.br@SD R:GLOBORJ
NSC TV FLORIANÓPOLIS - SC=M:NSCTVFlorianopolis.br@SD R:GLOBORJ
NSC TV CRICIÚMA - SC=M:NSCTVCriciuma.br@SD R:GLOBORJ
NSC TV BLUMENAU - SC=M:NSCTVBlumenau.br@SD R:GLOBORJ
NSC TV JOINVILLE - SC=M:NSCTVJoinville.br@SD R:GLOBORJ
RBS TV PORTO ALEGRE - RS=M:RBSTVPortoAlegre.br@SD R:GLOBORJ
RECORD=M:RecordTVSaoPaulo.br@SD R:RECORSP R:RECORDRJ
RECORD - SP=M:RecordTVSaoPaulo.br@SD R:RECORSP R:RECORDRJ
RECORD BAHIA - BA=M:RecordTVItapoan.br@SD M:br#record-bahia R:RECORDRJ
RECORD GOIÁS - GO=M:RecordTVGoias.br@SD R:RECORDRJ
RECORD MINAS - MG=M:RecordTVMinas.br@SD R:RECORDRJ
RECORD BELÉM - PA=M:RecordTVBelem.br@SD R:RECORDRJ
RECORD RIO - RJ=M:RecordTVRio.br@SD R:RECORDRJ
TV GUAJARÁ - PA=M:SBTPara.br@SD R:SBTRJ
TV PARAENSE - PA=M:SBTPara.br@SD R:SBTRJ
SCC SBT - SC=M:br#sbt-santa-catarina-hd V:lch3180 R:SBTRJ
TV ANTENA 10 - PI=M:TVAntena10.br@SD M:br#tv-antena-10-hd V:lch3187 R:RECORDRJ
TV CONQUISTA - MT=M:br#recordtv-cuiaba M:RecordTVCabralia.br@SD R:RECORDRJ
TV VILA REAL - MT=M:br#recordtv-cuiaba M:RecordTVCabralia.br@SD R:RECORDRJ
TV GUARARAPES - PE=M:TVClube.br@SD R:RECORDRJ
REDE MEIO NORTE - PI=M:RedeMeioNorte.br@SD M:br#meio-norte-hd
TV GAZETA - GO=M:TVGazeta.br@SD M:br#gazeta-hd
TV GAZETA NORTE DE MINAS - MG=M:TVGazeta.br@SD M:br#gazeta-hd
RECORD - RS=M:RecordRS.br@SD M:br#record-tv-rs R:RECORDRJ
RECORD LITORAL E VALE - SP=M:RecordTVPaulista.br@SD R:RECORDRJ
TV THATHI CAMPINAS - SP=M:RecordTVPaulista.br@SD R:RECORDRJ
TV PAJUÇARA - AL=M:TVPajucara.br@SD R:RECORDRJ
TV TROPICAL - RN=M:br#tv-tropical-1 M:br#tv-tropical-hd-1 R:RECORDRJ
SIC TV - RO=M:br#sic-tv-hd M:SICTV.br@SD
NDTV JOINVILLE - SC=M:br#record-florianopolis R:RECORDRJ
SBT=M:SBTNacional.br@SD R:SBTSP R:SBTRJ
SBT - SP=M:br#sbt-s-o-paulo R:SBTSP R:SBTRJ
SBT INTERIOR - SP=M:br#sbt-s-o-paulo R:SBTRJ
VTV - SP=M:br#sbt-s-o-paulo R:SBTSP
SBT RIO - RJ=M:SBTRio.br@SD R:SBTRJ
SBT - RS=M:br#sbt-rs R:SBTRJ
SBT PARÁ - PA=M:SBTPara.br@SD R:SBTRJ
SBT BRASÍLIA - DF=M:br#sbt-brasilia R:SBTRJ
TV PONTA VERDE - AL=M:br#sbt-maceio R:SBTRJ
TV CIDADE VERDE - PI=M:br#sbt-piaui R:SBTRJ
TV SERRA DOURADA - GO=M:TVSerraDourada.br@SD M:br#sbt-goiania-tv-serra-dourada R:SBTRJ
TV ALTEROSA - MG=M:br#tv-alterosa R:SBTRJ
TV ARATU - BA=M:TVAratu.br@SD R:SBTRJ
REDE MASSA - PR=M:RedeMassa.br@SD R:SBTRJ
TV JORNAL - PE=M:TVJornalCaruaru.br@SD M:br#tv-jornal-hd R:SBTRJ
TV JANGADEIRO - CE=M:TVJangadeiro.br@SD R:SBTRJ
TV DIFUSORA SÃO LUÍS - MA=M:br#rede-difusora-hd M:TVDifusoraSaoLuis.br@SD R:SBTRJ
TV DIFUSORA SÃO LUÍS 2 - MA=M:br#rede-difusora-hd M:TVDifusoraSaoLuis.br@SD R:SBTRJ
BAND=M:BandSaoPaulo.br@SD R:BANDSP R:BANDRJ
BAND - SP=M:BandSaoPaulo.br@SD R:BANDSP R:BANDRJ
BAND CAMPINAS - SP=M:br#band-campinas M:br#band-campinas-hd M:BandSaoPaulo.br@SD R:BANDRJ
BAND VALE - SP=M:br#band-vale M:BandSaoPaulo.br@SD R:BANDRJ
BAND RIO - RJ=M:br#band-rio R:BANDRJ
BAND MINAS - MG=M:br#band-minas R:BANDRJ
BAND BAHIA - BA=M:BandBahia.br@SD R:BANDRJ
BAND CEARÁ - CE=M:br#nordestv-hd R:BANDRJ
TV TRIBUNA - PE=M:TVTribuna.br@SD M:br#tv-tribuna-hd-1 R:BANDRJ
RBA TV - PA=M:RBATV.br@SD R:BANDRJ
BAND BRASÍLIA - DF=M:br#band-brasilia R:BANDRJ
BAND PARANÁ - PR=M:BandCuritiba.br@SD R:BANDRJ
BAND - RS=M:br#band-porto-alegre R:BANDRJ
BAND NATAL - RN=M:br#band-natal-hd R:BANDRJ
BAND AMAZONAS - AM=M:BandAmazonas.br@SD
SGC TV - RO=M:RedeTVRondonia.br@SD M:br#redetv-porto-velho R:REDETVSP
REDETV! PARANÁ - PR=R:REDETVSP
REDE TV MAIS - PR=R:REDETVSP
REDE TV - TO=R:REDETVSP
TV PAMPA - RS=M:br#rede-tv-pampa M:TVPampa.br@SD
REDE MINAS - MG=M:RedeMinas.br@SD
TV DIÁRIO - CE=M:TVDiario.br@SD
NGT=M:br#rede-ngt-nova-geracao-de-televisao
TVE - BA=M:TVEBahia.br@SD M:br#tv-educativa-da-bahia-hd
TV ARAPUAN - PB=M:br#tv-arapuan
TV A CRITICA - AM=M:TVACritica.br@SD
AMAZON SAT - AM=M:AmazonSat.br@SD
TV ALDEIA - AC=M:br#tv-aldeia
CHEF TV=V:lch2064 M:ChefTV.br@SD
TERRA VIVA=V:lch5553 M:TerraViva.br@SD
CANAL GOV=C:Canal GOV HD V:lch86
RIT TV=V:lch204
CANAL EDUCAÇÃO=C:Canal Educacao V:lch48
TV ESCOLA=M:TVEscola.br@SD
PREMIERE 8=V:lch2439 M:br#premiere-8
TRUTV=M:truTV.br@SD
Fox News - EUA=V:lch2045 M:FoxNewsChannel.us@SD
TV CÂMARA=M:TVCamara.br@SD C:TV Camara P:TVCamara.br
REDE SÉCULO 21=V:lch3401 M:br#rede-seculo-21-hd
TV EVANGELIZAR=V:lch7185
REDE GOSPEL=M:RedeGospel.br@SD C:REDE GOSPEL
REDE SUPER=M:RedeSuper.br@SD
REDE FAMÍLIA - SP=M:br#rede-familia-hd
FONTE TV - GO=C:FONTE TV
Canção Nova - Portugal=P:TVCancaoNova.pt
Kuriakos TV - Portugal=P:KuriakosTV.pt
MOVIESPHERE=P:MovieSphere.us
MYTIME MOVIE NETWORK=P:MyTimeMovieNetwork.br
TVI Reality - Portugal=P:TVIReality.pt
TVI Ficção - Portugal=P:TVIFiccao.pt P:VPlusTVI.pt
Sport TV + - Portugal=P:SportTVPlus.pt
Sport TV 1 - Portugal=P:SportTV1.pt
Sport TV 2 - Portugal=P:SportTV2.pt
Sport TV 3 - Portugal=P:SportTV3.pt
Sport TV 4 - Portugal=P:SportTV4.pt
Sport TV 5 - Portugal=P:SportTV5.pt
Sport TV 6 - Portugal=P:SportTV6.pt
DAZN 1=P:DAZN1.pt
DAZN 2=P:DAZN2.pt
DAZN 3=P:DAZN3.pt
DAZN 4=P:DAZN4.pt
DAZN 5=P:DAZN5.pt
"""
BR = timezone(timedelta(hours=-3))
AGORA = datetime.now(timezone.utc)


def slug(s):
    s = unicodedata.normalize("NFD", s.replace("+", " mais ").replace("&", " e "))
    s = s.encode("ascii", "ignore").decode().lower()
    return "h-" + re.sub(r"[^a-z0-9]+", "-", s).strip("-")


MINUSC = set("""de da do das dos e a o as os em no na nos nas com para por pelo pela ou ao aos à às um uma
que se sem me te of the vs x""".split())
MEIO = MINUSC | set("como entre sobre contra quando desde onde with from versus pelos pelas numa pra seu sua los las del for and não".split())
SIGLAS = set("""ESPN HBO UFC NBA NFL NHL DAZN EUA UOL CSI NCIS RIT AMC AXN EPTV ISTV AWTV UTV AG TVE TVI TVCOM
SIC RBA EUTV STZ RTP SESC SENAI IMPD VEJA+ II III IV VI VII VIII IX XX XXI USA MMA PFL WWE FIFA UEFA BATV IURD
TVA UNISUL UFOP UESB HGTV KTO EWTN DPA BET ACM CNBC CBN EBC OAB STF INSS SUS GP DJ MC VIP FM AM
GE FX SBN KKTV RS TG AÇ EWTN UFOP CNB SDP INT DVD ID TVC TVE XXX DAC NGT""".split())
ESPECIAIS = {"icarly": "iCarly", "macgyver": "MacGyver", "masterchef": "MasterChef", "wandavision": "WandaVision",
             "disneyplus": "DisneyPlus", "pontv": "PonTV", "conectv": "ConecTV", "brazitv": "BraziTV", "tv+pet": "TV+Pet",
             "webtv": "WebTV", "ararutv": "AraruTV", "kidsmais": "KidsMais", "zoomoo": "ZooMoo", "bandnews": "BandNews",
             "petlovers": "PetLovers", "urbandocs": "UrbanDocs", "ondemand": "OnDemand", "caze": "Cazé",
             "ducktales": "DuckTales", "thundercats": "ThunderCats", "cor-de-rosa": "Cor-de-Rosa", "redetv": "RedeTV",
             "videonews": "VideoNews", "videobrasil": "VideoBrasil", "luis": "Luís",
             "dogtv": "DogTV", "trutv": "truTV", "portatv": "PortaTV", "intertv": "InterTV", "brasil:": "Brasil",
             "inuyasha": "InuYasha", "adorocinema": "AdoroCinema", "failarmy": "FailArmy", "tiktok": "TikTok",
             "sportv": "SporTV", "nsports": "NSports", "sportynet": "SportyNet", "moviesphere": "MovieSphere",
             "netmovies": "NetMovies", "mytime": "MyTime", "naturetime": "NatureTime", "rupaul's": "RuPaul's",
             "wtj": "WTJ", "brasileirinhas": "Brasileirinhas", "onlyfans": "OnlyFans", "petropolis": "Petrópolis",
             "politica": "Política", "euronews": "Euronews", "h&h": "H&H", "a&e": "A&E", "fbi": "FBI", "bis": "BIS", "catve2": "Catve2", "j3news": "J3News", "kfood": "KFood",
             "eteimoso": "ETeimoso", "jojo’s": "JoJo’s", "bojack": "BoJack", "familia": "Família", "reconcavo": "Recôncavo",
             "cicero": "Cícero", "parana": "Paraná", "cuiaba": "Cuiabá", "curuça": "Curuçá", "paroquia": "Paróquia",
             "paranavai": "Paranavaí", "maceio": "Maceió"}


def capitalizar(s):
    """Primeira letra maiuscula e o resto minusculo, preservando siglas."""
    if "_" in s and " " not in s:
        s = s.replace("_", " ")
    letras = [c for c in s if c.isalpha()]
    gritado = len(letras) > 2 and sum(c.isupper() for c in letras) / len(letras) > 0.8
    saida, inicio = [], True
    for w in s.split():
        nucleo = re.sub(r"^\W+|\W+$", "", w)
        baixo = nucleo.lower()
        novo = nucleo
        if nucleo and gritado:
            sigla = nucleo in SIGLAS or (len(nucleo) > 1 and not re.search(r"[AEIOUYÀ-Ý]", nucleo)
                                         and nucleo not in ("MR", "DR", "SR", "JR", "ST", "MS", "VS"))
            if baixo in ESPECIAIS:
                novo = ESPECIAIS[baixo]
            elif baixo in MINUSC and not inicio:
                novo = baixo
            elif not sigla and not re.search(r"\d|\.\w", nucleo):
                novo = re.sub(r"(^|[-/])(\w)", lambda m: m[1] + m[2].upper(), baixo)
        elif nucleo and nucleo.islower() and (not saida or (len(nucleo) > 2 and baixo not in MEIO)):
            novo = nucleo[0].upper() + nucleo[1:]
        saida.append(w.replace(nucleo, novo, 1) if nucleo else w)
        inicio = w[-1] in ":-–|!?/"
    return " ".join(saida)


# pais no fim do nome: "MTV - Suécia"
SIGLA = {n: s for s, n in (x.split(" ", 1) for x in """EUA EUA|ITA Itália|GBR Reino Unido|DIN Dinamarca|ALE Alemanha|SUE Suécia|MEX México|FRA França|NOR Noruega|ESP Espanha|CAN Canadá|IND Índia|POR Portugal|POL Polônia|COR Coreia do Sul|ROM Romênia|HOL Holanda|RUS Rússia|GRE Grécia|TUR Turquia|CHI Chile|AUS Austrália|CHN China|UCR Ucrânia|HUN Hungria|EAU Emirados Árabes|TCH República Tcheca|DOM República Dominicana|FIN Finlândia|IRQ Iraque|ARG Argentina|MDA Moldávia|CRO Croácia|INA Indonésia|SER Sérvia|ALB Albânia|VEN Venezuela|NIG Nigéria|NZL Nova Zelândia|PER Peru|COL Colômbia|LIB Líbano|CAM Camboja|EGI Egito|ISR Israel|TKM Turcomenistão|SAU Arábia Saudita|CAT Catar|EST Estônia|TAI Tailândia|GEO Geórgia|CAZ Cazaquistão|BEN Benin|AUT Áustria|ESL Eslováquia|MKD Macedônia do Norte|VIE Vietnã|HON Honduras|PAR Paraguai|SUI Suíça|IRA Irã|BIH Bósnia|BOL Bolívia|CRC Costa Rica|EQU Equador|UGA Uganda|BUL Bulgária|AZE Azerbaijão|TOG Togo|SOM Somália|QUE Quênia|BEL Bélgica|LUX Luxemburgo|FIL Filipinas|TRI Trinidad e Tobago|PAQ Paquistão|MOZ Moçambique|BUR Burundi|IRL Irlanda|PLE Palestina|CMR Camarões|MON Mônaco|FAR Ilhas Faroé|CHP Chipre|MNE Montenegro|LIT Lituânia|NEP Nepal|SRI Sri Lanka|SGP Singapura|RSA África do Sul|TUN Tunísia|CUR Curaçao|JAP Japão|CIV Costa do Marfim|SIR Síria|SLV El Salvador|URU Uruguai|AND Andorra|AFG Afeganistão|ANT Antígua|LCA Santa Lúcia|RUA Ruanda|MTQ Martinica|CHA Chade|HKG Hong Kong|JOR Jordânia|BLR Belarus|KOS Kosovo|LET Letônia|MLT Malta|BAN Bangladesh|ARM Armênia|BON Bonaire|MGL Mongólia|MAS Malásia|GLP Guadalupe|ISL Islândia|SUD Sudão|GUA Guatemala|BLZ Belize|ANG Angola|MLI Mali|TWN Taiwan|TAN Tanzânia|SEN Senegal|GEQ Guiné Equatorial|RDC Congo|PAN Panamá|VAT Vaticano|EVN Eslovênia|QUI Quirguistão""".split("|"))}
PAIS = re.compile(" - (" + "|".join(SIGLA) + ")$")


def nome_bonito(nome):
    if PAIS.search(nome):
        return nome
    letras = [c for c in nome if c.isalpha()]
    if len(letras) > 3 and sum(c.isupper() for c in letras) / len(letras) < 0.8:
        return nome
    s = capitalizar(re.sub(r",(?=[^\W\d])", ", ", nome).upper())
    s = s.replace("TV a Folha", "TV A Folha").replace("TV Tem ", "TV TEM ").replace("XXX a ", "XXX A ").replace("TV a Critica", "TV A Crítica")
    # sigla do estado no fim: "TV Brusque - SC"
    return re.sub(r"( - (?:Gazeta )?)([A-Za-z]{2})$", lambda m: m[1] + m[2].upper(), s)


def hora(t):
    t = t.strip()
    f = "%Y%m%d%H%M%S %z" if " " in t else "%Y%m%d%H%M%S"
    d = datetime.strptime(t, f)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def local(t, uf):
    """Troca o nome do telejornal do Rio ou de Sao Paulo por um nome neutro nas outras pracas."""
    for sigla, bomdia in (("RJ", "Rio"), ("SP", "SP|São Paulo")):
        if uf != sigla:
            t = re.sub(r"^(Boletim )?%s ?([12])\b.*$" % sigla, r"\1Telejornal Local \2ª Edição", t)
            if not (sigla == "SP" and uf == "MG"):
                t = re.sub(r"^(Bom Dia) (%s)$" % bomdia, "Telejornal Local da Manhã", t)
            t = re.sub(r"^(Balanço Geral|Cidade Alerta|Globo Esporte|Brasil Urgente)( Manhã)? (- )?(%s|%s)\b" % (sigla, bomdia), r"\1\2", t)
    return t


def baixar(url, alvo=None):
    """Sem alvo: {canal: grade}. Com alvo ({chave do nome: ids}): (grades, {canal: (ordem, ids)}) so do que casou."""
    r = urllib.request.Request(url, headers={"User-Agent": "epg-h"})
    b = urllib.request.urlopen(r, timeout=120 if alvo is None else 25).read()
    if url.endswith(".gz"):
        b = gzip.decompress(b)
    elif url.endswith(".xz"):
        b = lzma.decompress(b)
    progs, nomes = {}, {}
    if alvo is not None:
        for c in re.finditer(rb'<channel\b[^>]*?\bid="([^"]*)"[^>]*>(.*?)</channel>', b, re.S):
            cid = html.unescape(c[1].decode("utf-8", "ignore"))
            for d in re.findall(rb"<display-name[^>]*>([^<]*)<", c[2]):
                for k in chaves(html.unescape(d.decode("utf-8", "ignore"))):
                    if k in alvo:
                        o = nomes.setdefault(cid, (k[0] == "~", set()))
                        nomes[cid] = (min(o[0], k[0] == "~"), o[1] | alvo[k])
        if not nomes:
            return {}, {}
    for _, p in ET.iterparse(io.BytesIO(b)):
        if p.tag != "programme":
            continue
        if alvo is not None and p.get("channel") not in nomes:
            p.clear()
            continue
        try:
            a, z = hora(p.get("start")), hora(p.get("stop"))
        except (AttributeError, ValueError):
            a = z = None
        if a and z > a and z > AGORA - timedelta(hours=6) and a < AGORA + timedelta(days=4):
            campos = [(t, e.text) for t in ("title", "sub-title", "desc", "category")
                      for e in p.findall(t)[:1] if e.text]
            if campos and campos[0][0] == "title":
                progs.setdefault(p.get("channel"), {})[a] = (z, campos)
        p.clear()
    return progs if alvo is None else (progs, nomes)


def chaves(nome):
    """Formas do nome para comparar: completo e sem palavras que variam (TV, HD, Channel)."""
    n = unicodedata.normalize("NFD", nome.replace("+", " mais ").replace("&", " e ")).encode("ascii", "ignore").decode().lower()
    n = re.sub(r"[\(\[].*?[\)\]]", " ", n)
    p = re.findall(r"[a-z0-9]+", n)
    p = [x for x in p if x not in ("hd", "fhd", "uhd", "4k", "sd")]
    curto = [x for x in p if x not in ("tv", "channel", "canal", "the", "canale", "television", "televisione")]
    r = ["".join(p)]
    if len("".join(curto)) >= 4:
        r.append("~" + "".join(curto))
    return [x for x in r if len(x) > 1]


def extras(faltam):
    """faltam: {sigla do pais: {id na lista: nome}}. Devolve {id: grade} casando nome dentro do pais."""
    from concurrent.futures import ThreadPoolExecutor
    tarefas = []
    for p in re.split(r"[|\n]", PAISES):
        sigla, mj, lg, *sh = p.split()
        urls = []
        if mj != "-":
            urls += [MJ + "SamsungTVPlus/%s.xml.gz" % mj, MJ + "Plex/%s.xml.gz" % mj]
        if lg != "-":
            urls.append(LG % lg)
        urls += {"EUA": [MJ + "Roku/all.xml.gz", TK % "US", TK % "FreeTV"], "GBR": [TK % "UK"], "MEX": [TK % "Latino"],
                 "AUS": [MJ + "au/all/epg.xml.gz"], "NZL": [MJ + "nz/epg.xml.gz"]}.get(sigla, [])
        urls += [SH % x for x in sh]
        if faltam.get(sigla):
            tarefas.append((sigla, urls))
    achados = {}

    def pais(t):
        sigla, urls = t
        alvo = {}
        for cid, nome in faltam[sigla].items():
            for i, k in enumerate(chaves(nome)):
                alvo.setdefault(k, set()).add(cid)
        ok = {}
        for url in urls:
            if len(ok) == len(faltam[sigla]) or datetime.now(timezone.utc) - AGORA > timedelta(minutes=8):
                break
            try:
                progs, nomes = baixar(url, alvo)
            except Exception as e:
                print("extra", sigla, url.rsplit("/", 2)[-2:], "sem resposta:", type(e).__name__, getattr(e, "code", ""))
                continue
            n = 0
            for fid, ids in sorted(nomes.items(), key=lambda x: x[1][0]):
                g = progs.get(fid, {})
                if not any(a <= AGORA < v[0] for a, v in g.items()):
                    continue
                for cid in ids[1]:
                    if cid not in ok:
                        ok[cid] = g
                        n += 1
            if n:
                print("extra", sigla, url.rsplit("/", 1)[-1], "+%d" % n)
        return ok

    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(pais, tarefas):
            achados.update(r)
    return achados


def main(saida):
    dados = {}
    for k, url in FONTES.items():
        try:
            for vez in (1, 2, 3, 4):
                try:
                    dados[k] = baixar(url)
                    break
                except Exception:
                    if vez == 4:
                        raise
                    time.sleep(vez * 10)
            print("fonte", k, len(dados[k]), "canais")
        except Exception as e:
            print("fonte", k, "FALHOU:", e)
            dados[k] = {}
    if len(dados["R"]) < 100:
        sys.exit("Fonte principal indisponivel: mantendo o guia anterior.")

    mapa = {}
    for l in MAPA.strip().splitlines():
        nome, alvos = l.rsplit("=", 1)
        mapa[slug(nome)] = [x for x in re.split(r" (?=[A-Z]:)", alvos)]

    # Plex: grade oficial, 3 dias a frente. LG: o arquivo cobre poucas horas, entao guarda o historico para achar os ciclos
    try:
        dados["Y"] = reforco.plex(sorted({x[2:] for v in mapa.values() for x in v if x[0] == "Y"}), AGORA)
        print("fonte Y", sum(bool(g) for g in dados["Y"].values()), "canais")
    except Exception as e:
        dados["Y"] = {}
        print("fonte Y FALHOU:", type(e).__name__, e)
    try:
        hist = reforco.historico({x for v in mapa.values() for x in v if x[0] in reforco.PAIS}, dados, AGORA,
                                 os.path.join(os.path.dirname(saida) or ".", "historico.json.gz"))
    except Exception as e:
        hist = {}
        print("historico FALHOU:", type(e).__name__, e)
    ciclos = 0

    canais, semgrade, grupos, real, aviso = {}, {}, {}, 0, 0
    linhas = open("canais.m3u8", encoding="utf-8").read().splitlines()
    for l in linhas:
        if not l.startswith("#EXTINF") or 'group-title="EVENTOS"' in l:
            continue
        grupo = (re.search(r'group-title="([^"]*)"', l) or [0, ""])[1]
        tid = (re.search(r'tvg-id="([^"]*)"', l) or [0, ""])[1]
        nome = re.split(r'",', l)[-1].strip()
        grupos.setdefault(tid, grupo)
        grupos.setdefault(slug(nome), grupo)
        pluto = re.fullmatch(r"[0-9a-f]{24}", tid)
        if slug(nome) in mapa and not pluto:
            cid, progs = slug(nome), {}
            for alvo in mapa[slug(nome)]:
                novos = dados[alvo[0]].get(alvo[2:], {})
                if sum(z > AGORA for z, _ in novos.values()) > (0 if alvo[0] in "LKIJSGU" else 3):
                    # a primeira fonte tem prioridade; as outras so preenchem buracos
                    usados = [(a, v[0]) for a, v in progs.items()]
                    for a, v in novos.items():
                        if all(v[0] <= i or a >= f for i, f in usados):
                            progs[a] = v
            lg = next((hist[x] for x in mapa[slug(nome)] if hist.get(x)), None)
            if lg:
                previsto = reforco.ciclo(lg, AGORA)
                so = None if previsto else reforco.unico({datetime.fromtimestamp(a, timezone.utc): (datetime.fromtimestamp(v[0], timezone.utc), [("title", v[1])]) for a, v in lg.items()})
                if so:
                    previsto = {AGORA + timedelta(hours=6 * i): (AGORA + timedelta(hours=6 * i + 6), [("title", so)]) for i in range(-1, 12)}
                ciclos += bool(reforco.tapa(progs, previsto, AGORA))
        else:
            cid, progs = tid, dados["R"].get(tid, {}) if tid else {}
            if pluto and not progs:
                # Pluto TV: guia oficial; sem descricao nos canais estrangeiros, para o arquivo ficar leve
                progs = {a: (z, [c for c in campos if c[0] != "desc" or not PAIS.search(nome)])
                         for a, (z, campos) in dados["T"].get(tid, {}).items()}
        if progs:
            if cid not in canais:
                real += 1
            canais[cid] = (nome, progs)
            continue
        cid = tid if pluto else slug(nome)
        if cid in canais:
            continue
        bonito = nome_bonito(nome)
        if grupo in ("DESENHOS 24H", "SÉRIES", "REALITY SHOWS", "NOVELAS E DORAMAS", "ANIME & TOKUSATSU") or VOD.match(nome) or nome.startswith("D.P.A. - "):
            titulo = bonito + " - 24 Horas"
        elif grupo == "ADULTO":
            titulo = "Programação Adulta"
        elif grupo == "CÂMERAS AO VIVO":
            titulo = "Imagens ao Vivo"
        elif grupo in ("RÁDIO", "MÚSICA 24 HORAS") and "|" not in nome and not re.search(" - [A-Z]{2}$", nome):
            titulo = bonito + " - Música 24 Horas"
        else:
            titulo = "Programação " + bonito
        ini = AGORA.astimezone(BR).replace(hour=0, minute=0, second=0, microsecond=0)
        canais[cid] = (nome, {ini + timedelta(hours=6 * i): (ini + timedelta(hours=6 * i + 6), [
            ("title", titulo), ("desc", "Grade de programação não disponível para este canal.")])
            for i in range(16)})
        aviso += 1
        if grupo not in ("ADULTO", "CÂMERAS AO VIVO", "RÁDIO", "MÚSICA 24 HORAS") and (PAIS.search(nome) or grupo not in ("SÉRIES", "REALITY SHOWS", "NOVELAS E DORAMAS", "DESENHOS 24H", "ANIME & TOKUSATSU")):
            semgrade[cid] = nome

    # grades publicadas no site da propria emissora (sites_epg.py): substituem o aviso fixo
    try:
        import sites_epg
        try:
            antigas = json.loads(urllib.request.urlopen(G + "hermens16/guia/epg/grades.json", timeout=30).read())
        except Exception:
            antigas = {}
        lidas, novas, avisos = sites_epg.ler(antigas, AGORA)
        json.dump(novas, open(os.path.join(os.path.dirname(saida) or ".", "grades.json"), "w", encoding="utf-8"), ensure_ascii=False)
        print("\n".join("site " + x for x in avisos))
        for cid, g in lidas.items():
            if cid in canais and any(z > AGORA for z, _ in g.values()) and (cid in semgrade or len({c[0][1] for _, c in canais[cid][1].values()}) < 2):
                nome = canais[cid][0]
                canais[cid] = (nome, {a: (z, [("title", t)]) for a, (z, t) in g.items()})
                semgrade.pop(cid, None)
                real, aviso = real + 1, aviso - 1
                print("site", cid, len(g), "programas")
    except Exception as e:
        lidas = {}
        print("sites_epg FALHOU:", type(e).__name__, e)

    # Globo e Band: a grade oficial da praca vale mais que qualquer outra fonte
    try:
        import pracas
        oficiais, avisos = pracas.ler(AGORA)
        print("\n".join(avisos))
        for cid, g in oficiais.items():
            if cid in canais:
                if semgrade.pop(cid, None):
                    real, aviso = real + 1, aviso - 1
                canais[cid] = (canais[cid][0], g)
    except Exception as e:
        print("pracas FALHOU:", type(e).__name__, e)

    # radios: grade semanal de cada emissora
    try:
        import radios_epg
        grades, avisos = radios_epg.ler(AGORA)
        print("\n".join(avisos))
        for cid, g in grades.items():
            if cid in canais:
                nome = canais[cid][0]
                canais[cid] = (nome, {a: (z, [("title", c[0][1] or "Programação " + nome_bonito(nome))]) for a, (z, c) in g.items()})
                real, aviso = real + 1, aviso - 1
    except Exception as e:
        print("radios FALHOU:", type(e).__name__, e)

    # canais de jogos: agenda de hoje e de amanha
    try:
        import jogos
        grades, avisos = jogos.ler(AGORA, {c: nome_bonito(v[0]) for c, v in canais.items()})
        print("\n".join(avisos))
        for cid, g in grades.items():
            canais[cid] = (canais[cid][0], g)
    except Exception as e:
        print("jogos FALHOU:", type(e).__name__, e)

    # afiliadas: a grade da rede completa os horarios que a emissora nao informa
    rede = {"h-tv-ufg-go": "TVBRASIL", "h-tv-plan-mg": "TVBRASIL", "h-guia-tv-pb": "TVBRASIL", "h-tv-serra-do-mar-sp": "TVBRASIL", "h-foz-tv-pr": "TVBRASIL", "h-entorno-sul-tv-df": "TVBRASIL",
            "h-nossa-tv-rn": "CULTURA", "h-tv-mais-news-mt": "CULTURA", "h-tvc-concordia-ms": "CULTURA",
            "h-tv-beltrao-pr": "TVBRASIL", "h-tv-horizonte-mg": "CULTURA", "h-record-manaus-am": "h-record-sp",
            "h-band-mais-sp": "h-band-sp",
            "6317ba014d4d040007227f72": "JPNEWS",
            "h-imperial-tv-ma": "REDETVSP", "h-tv-guara-caxias-ma": "REDETVSP", "h-o-dia-tv-pi": "REDETVSP", "h-sgc-tv-ro": "REDETVSP",
            "h-tve-ms": "TVBRASIL", "h-tv-brasil-oeste-mt": "REDEBRASIL",
            "h-tv-brasil-central-go": "CULTURA", "h-tv-nova-nordeste-pe": "CULTURA"}
    for cid, mae in rede.items():
        if cid not in canais or mae not in canais:
            continue
        nome, g = canais[cid]
        if cid in semgrade:
            semgrade.pop(cid)
            g, real, aviso = {}, real + 1, aviso - 1
        for a, (z, campos) in canais[mae][1].items():
            if all(v[0] <= a or i >= z for i, v in g.items()):
                g[a] = (z, campos)
        canais[cid] = (nome, g)
    # quem usa a grade da cabeca de rede nao pode mostrar o telejornal de outro estado
    for cid, (nome, g) in canais.items():
        uf = re.search(r" - ([A-Z]{2})$", nome.strip())
        if uf and grupos.get(cid) == "TV ABERTA":
            canais[cid] = (nome, {a: (z, [(t, local(v, uf[1]) if t == "title" else v) for t, v in campos]) for a, (z, campos) in g.items()})
    # buracos no meio da grade dos sites: mostra o nome do canal em vez de nada
    for cid in lidas:
        if cid in canais and cid not in semgrade:
            nome, g = canais[cid]
            ordem = sorted(g)
            for a, b in zip(ordem, ordem[1:]):
                i = g[a][0]
                while i < b:
                    f = min(b, i + timedelta(hours=6))
                    g[i] = (f, [("title", "Programação " + nome_bonito(nome))])
                    i = f

    # canais internacionais coletados por epg/mundo.py (ramo "mundo")
    try:
        mundo = json.loads(gzip.decompress(urllib.request.urlopen(G + "hermens16/guia/mundo/grade.json.gz", timeout=60).read()))
        n = 0
        for cid, g in mundo.items():
            if cid in semgrade and not re.match(r"(France 24 (English|Arabic)|Telesur English|Canale 10) - ", semgrade[cid]):  # as fontes trazem a grade de outro canal
                nome = canais[cid][0] if cid in canais else semgrade[cid]
                h = {datetime.fromtimestamp(a, timezone.utc): (datetime.fromtimestamp(z, timezone.utc), [("title", sites_epg.bonito(t))] + ([("sub-title", e)] if e else [])) for a, z, t, e in g}
                if any(z > AGORA for z, _ in h.values()):
                    canais[cid] = (nome, h)
                    semgrade.pop(cid)
                    real, aviso, n = real + 1, aviso - 1, n + 1
        print("mundo:", n, "canais com grade")
    except Exception as e:
        print("mundo FALHOU:", type(e).__name__, e)

    # segunda chance: fontes extras por nome e pais
    faltam = {}
    for cid, nome in semgrade.items():
        m = PAIS.search(nome)
        faltam.setdefault(SIGLA[m[1]] if m else "BRA", {})[cid] = nome[:m.start()] if m else nome
    for cid, g in extras(faltam).items():
        nome = canais[cid][0]
        canais[cid] = (nome, {a: (z, [c for c in campos if c[0] != "desc" or not PAIS.search(nome)]) for a, (z, campos) in g.items()})
        real, aviso = real + 1, aviso - 1

    # fonte que falhou ou encolheu: o que ja estava no guia publicado e ainda vai passar tapa os buracos
    fixo = lambda t: t.startswith("Programação ") or t.endswith(" - 24 Horas") or t in ("24 Horas", "Imagens ao Vivo", "Programação Adulta")
    try:
        antes, n = baixar(G + "hermens16/guia/epg/guia.xml.gz"), 0
    except Exception as e:
        antes, n = {}, 0
        print("guia anterior FALHOU:", type(e).__name__, e)
    for cid, (nome, progs) in list(canais.items()):
        so_aviso = all(fixo(c[0][1]) for _, c in progs.values())
        velho = {a: (z, c + [("ok", "1")]) for a, (z, c) in antes.get(cid, {}).items() if not fixo(c[0][1]) and z > AGORA}
        if velho:
            g = {} if so_aviso else progs
            if reforco.tapa(g, velho, AGORA):
                n += 1
                canais[cid] = (nome, g)
                if so_aviso:
                    real, aviso = real + 1, aviso - 1
    print("ciclos:", ciclos, "canais | guia anterior completou", n, "canais")

    # buracos e depois do fim da grade: canal de um programa so continua com o nome dele; os outros mostram o aviso
    for cid, (nome, progs) in canais.items():
        ant = None
        for a in sorted(progs):  # sobrepostos: o anterior termina quando o seguinte comeca
            if ant and a < progs[ant][0]:
                if a - ant < timedelta(minutes=5):
                    del progs[a]
                    continue
                progs[ant] = (a, progs[ant][1])
            ant = a
        tit = reforco.unico(progs) or "Programação " + nome_bonito(nome)
        ordem = sorted(progs)
        fim = progs[ordem[0]][0]
        for a in ordem[1:] + [max(AGORA + timedelta(hours=48), fim)]:
            ini = max(fim, AGORA - timedelta(hours=1))
            while a - ini >= timedelta(minutes=5):
                z = min(a, ini + timedelta(hours=6))
                progs[ini] = (z, [("title", tit)])
                ini = z
            fim = max(fim, progs[a][0] if a in progs else a)

    # grupo EVENTOS: as posicoes sao fixas (h-evento-01...) e so o nome do jogo muda na lista
    ini = AGORA.astimezone(BR).replace(hour=0, minute=0, second=0, microsecond=0)
    for n in range(1, 61):
        canais["h-evento-%02d" % n] = ("Evento %02d" % n, {ini + timedelta(hours=6 * i): (ini + timedelta(hours=6 * i + 6), [
            ("title", "Jogos do Dia" if n == 1 else "Evento ao Vivo"),
            ("desc", "O jogo e o horário estão no nome do canal.")]) for i in range(16)})

    tv = ET.Element("tv", {"generator-info-name": "hermens16/guia"})
    for cid, (nome, _) in canais.items():
        ET.SubElement(ET.SubElement(tv, "channel", id=cid), "display-name").text = nome_bonito(nome)
    conhecidas = set()
    for cid, (nome, progs) in canais.items():
        conhecidas |= titulos.aprende(nome, grupos.get(cid, ""), [c[0][1] for _, c in progs.values() if ("ok", "1") not in c])
    for cid, (nome, progs) in canais.items():
        fim, fila = None, []
        for a in sorted(progs):
            z, campos = progs[a]
            if fim and a < fim:
                continue
            fim = z
            p = ET.SubElement(tv, "programme", start=a.astimezone(BR).strftime("%Y%m%d%H%M%S %z"),
                              stop=z.astimezone(BR).strftime("%Y%m%d%H%M%S %z"), channel=cid)
            tit = None
            pronto = ("ok", "1") in campos
            pecas = []
            for t, v in campos:
                if pronto:  # veio do guia anterior, ja tratado
                    if t != "ok":
                        pecas.append([t, v])
                    continue
                if t == "title":
                    v = tit = titulos.com_codigo(titulos.titulo(capitalizar(v), nome_bonito(nome)), v, dict(campos).get("sub-title"),
                                                 nome, grupos.get(cid, ""), conhecidas, a.astimezone(BR).timetuple().tm_yday)
                    if v == "Batv":
                        v = "BATV"
                elif t == "sub-title":
                    v = titulos.subtitulo(capitalizar(v))
                    if not v or v == tit:
                        continue
                elif t != "desc":
                    v = capitalizar(v)
                pecas.append([t, v])
            sub = next((v for t, v in pecas if t == "sub-title"), "")
            fila.append((p, pecas, titulos.sem_canal(pecas[0][1], sub, nome_bonito(nome))[0]))
        # se sobraria sempre o mesmo texto no canal inteiro, o nome do canal continua
        sobras = {novo for _, pecas, novo in fila if novo != pecas[0][1]}
        for p, pecas, novo in fila:
            if novo != pecas[0][1] and (len(sobras) > 1 or titulos.codigo(novo)):
                pecas = [["title", novo]] + [x for x in pecas[1:] if x[0] != "sub-title"]
            for t, v in pecas:
                ET.SubElement(p, t, lang="pt").text = titulos.nome_antes(v, nome_bonito(nome)) if t == "title" else v
    with gzip.open(saida, "wb") as f:
        ET.ElementTree(tv).write(f, encoding="utf-8", xml_declaration=True)
    print("programacao real:", real, "| avisos fixos:", aviso)


if __name__ == "__main__":
    main(sys.argv[1])
