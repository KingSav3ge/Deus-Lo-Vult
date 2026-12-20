// These macors (variables) are just for easy pesudo-system of titles (ancillary) levels
// I recommend to use them in table below, but it is not neccesary (you can put numbers directly inside the table)
// You can add, edit and delete them as you want, of course
let VERY_LOW_LEVEL = -3;
let LOW_LEVEL = -2;
let LESSER_LEVEL = -1;
//------------------------------
// DONT REMOVE THIS ONE THOUGH - ITS USED AS 'DEFAULT' LEVEL FOR ALL TITLES,
// THAT DOES NOT HAVE SPECFIED LEVEL IN TABLE BELOW
// (but its okay to edit its value)
let DEFAULT_TITLE_LEVEL = 0;
//----------------------------------
let UPPER_LEVEL = 1;
let HIGH_LEVEL = 2;
let VERY_HIGH_LEVEL = 3;
let HIGHEST_LEVEL = 4;

//=====================================================================================

// This table contains specfied titles (ancillaries) and thier levels
// Later, in script if general has more than one title
// Its decieded which one to 'use' by comparing each one reamaining and picking the 'highest' one

// Titles (ancillaries), that don't have defined level here (their keys aren't inside this table)
// will have 'DEFAULT_TITLE_LEVEL' value

let data = {

	//TEMPLATE:
	//["{ancillary_key}"] = {TITLE_LEVEL},

	//EXAMPLES:
	//["dearmad_holy_roman_emperor"] = HIGHEST_LEVEL,
	//["dearmad_antioch"] = UPPER_LEVEL

	// DLVA: ranked by the first word of the title's English name (King and Caliph first,
	// then Prince, Duke, Count and Emir); Lord, Governor and the rest keep the default.
	["idearmad_Acre"] = UPPER_LEVEL, // Emir of Acre
	["idearmad_adana"] = UPPER_LEVEL, // Emir of Adana
	["idearmad_ajaccio"] = UPPER_LEVEL, // Emir of Ajaccio
	["idearmad_aleppo"] = UPPER_LEVEL, // Emir of Aleppo
	["idearmad_alexandria"] = HIGHEST_LEVEL, // Caliph of Alexandria
	["idearmad_algiers"] = UPPER_LEVEL, // Emir of Algiers
	["idearmad_angers"] = UPPER_LEVEL, // Emir of Anjou
	["idearmad_antioch"] = VERY_HIGH_LEVEL, // Prince of Antioch
	["idearmad_antwerp"] = UPPER_LEVEL, // Emir of Brabant
	["idearmad_arguin"] = UPPER_LEVEL, // Emir of Arguin
	["idearmad_arhus"] = UPPER_LEVEL, // Emir of Arhus
	["idearmad_baghdad"] = HIGHEST_LEVEL, // Caliph of Baghdad
	["idearmad_bern"] = VERY_HIGH_LEVEL, // Prince of Switzerland
	["idearmad_bologna"] = VERY_HIGH_LEVEL, // Prince of Bologna
	["idearmad_bordeaux"] = HIGHEST_LEVEL, // Caliph of Aquitaine
	["idearmad_bran"] = UPPER_LEVEL, // Emir of Bran
	["idearmad_breslau"] = UPPER_LEVEL, // Emir of Breslau
	["idearmad_bruges"] = UPPER_LEVEL, // Emir of Flandres
	["idearmad_bucharest"] = UPPER_LEVEL, // Emir of Bucharest
	["idearmad_budapest"] = HIGHEST_LEVEL, // Caliph of Hungary
	["idearmad_bulgar"] = HIGHEST_LEVEL, // Caliph of the Bulgars
	["idearmad_caen"] = UPPER_LEVEL, // Emir of Normandy
	["idearmad_caernarvon"] = UPPER_LEVEL, // Emir of Llandeilo
	["idearmad_caesarea"] = UPPER_LEVEL, // Emir of Caesarea
	["idearmad_cagliari"] = UPPER_LEVEL, // Emir of Cagliari
	["idearmad_cairo"] = HIGHEST_LEVEL, // Caliph of Cairo
	["idearmad_caribbean"] = HIGHEST_LEVEL, // Caliph of the Caribbean
	["idearmad_cholula"] = UPPER_LEVEL, // Emir of Cholula
	["idearmad_constantinople"] = HIGHEST_LEVEL, // Caliph of Istanbul
	["idearmad_cordoba"] = VERY_HIGH_LEVEL, // Prince of Cordoba
	["idearmad_corinth"] = UPPER_LEVEL, // Emir of Corinth
	["idearmad_damascus"] = UPPER_LEVEL, // Emir of Damascus
	["idearmad_dijon"] = UPPER_LEVEL, // Emir of Bourgogne
	["idearmad_dongola"] = UPPER_LEVEL, // Emir of Dongola
	["idearmad_dublin"] = UPPER_LEVEL, // Emir of Ireland
	["idearmad_durazzo"] = UPPER_LEVEL, // Emir of Epirus
	["idearmad_edessa"] = UPPER_LEVEL, // Emir of Edessa
	["idearmad_edinburgh"] = UPPER_LEVEL, // Emir of Edinburgh
	["idearmad_florence"] = HIGHEST_LEVEL, // Caliph of Toscana
	["idearmad_fortaleza"] = UPPER_LEVEL, // Emir of Fortaleza
	["idearmad_frankfurt"] = VERY_HIGH_LEVEL, // Grand Emir of Frankfurt
	["idearmad_gaza"] = UPPER_LEVEL, // Emir of Gaza
	["idearmad_genoa"] = VERY_HIGH_LEVEL, // Prince of Genova
	["idearmad_granada"] = VERY_HIGH_LEVEL, // Prince of Granada
	["idearmad_halych"] = UPPER_LEVEL, // Emir of Halych
	["idearmad_hamburg"] = HIGHEST_LEVEL, // Caliph of Sachsen
	["idearmad_helsinki"] = HIGHEST_LEVEL, // Caliph of Helsinki
	["idearmad_hohenstauffen"] = UPPER_LEVEL, // Emir of Schwaben
	["idearmad_iasi"] = UPPER_LEVEL, // Emir of Iasi
	["idearmad_iconium"] = UPPER_LEVEL, // Emir of Iconium
	["idearmad_innsbruck"] = UPPER_LEVEL, // Emir of Tyrol
	["idearmad_inverness"] = UPPER_LEVEL, // Emir of Inverness-Shire
	["idearmad_iraklion"] = UPPER_LEVEL, // Emir of Iraklion
	["idearmad_jedda"] = UPPER_LEVEL, // Emir of Jedda
	["idearmad_jerusalem"] = HIGHEST_LEVEL, // Caliph of Jerusalem
	["idearmad_kiev"] = VERY_HIGH_LEVEL, // Prince of Kiev
	["idearmad_krakow"] = HIGHEST_LEVEL, // Caliph of the Poles
	["idearmad_leon"] = HIGHEST_LEVEL, // Sultan of Castilla & Leon
	["idearmad_lisbon"] = UPPER_LEVEL, // Emir of Lisbon
	["idearmad_london"] = UPPER_LEVEL, // Emir of England
	["idearmad_magdeburg"] = UPPER_LEVEL, // Emir of Brandenburg
	["idearmad_marrakesh"] = HIGHEST_LEVEL, // Caliph of Marrakesh
	["idearmad_marseille"] = UPPER_LEVEL, // Emir of Provence
	["idearmad_metz"] = HIGHEST_LEVEL, // Sultan of Lorraine
	["idearmad_miccosukee"] = UPPER_LEVEL, // Emir of Miccosukee
	["idearmad_milan"] = VERY_HIGH_LEVEL, // Prince of Milano
	["idearmad_moscow"] = UPPER_LEVEL, // Emir of Moscow
	["idearmad_mosul"] = UPPER_LEVEL, // Emir of Mosul
	["idearmad_naples"] = UPPER_LEVEL, // Emir of Naples
	["idearmad_nicaea"] = HIGHEST_LEVEL, // Caliph of Nicea
	["idearmad_nicosia"] = UPPER_LEVEL, // Emir of Nicosia
	["idearmad_nottingham"] = UPPER_LEVEL, // Emir of Midlands
	["idearmad_novgorod"] = UPPER_LEVEL, // Emir of Novgorod
	["idearmad_nuremburg"] = UPPER_LEVEL, // Emir of Franken
	["idearmad_oslo"] = UPPER_LEVEL, // Greve of Oslo
	["idearmad_palermo"] = UPPER_LEVEL, // Emir of Palermo
	["idearmad_pamplona"] = HIGHEST_LEVEL, // Caliph of Navarra
	["idearmad_paris"] = HIGHEST_LEVEL, // Caliph of France
	["idearmad_prague"] = UPPER_LEVEL, // Emir of Bohmen
	["idearmad_ragusa"] = UPPER_LEVEL, // Emir of Ragusa
	["idearmad_rennes"] = UPPER_LEVEL, // Emir of Bretagne
	["idearmad_rheims"] = UPPER_LEVEL, // Emir of Champagne
	["idearmad_rhodes"] = UPPER_LEVEL, // Emir of Rhodes
	["idearmad_riga"] = UPPER_LEVEL, // Emir of Riga
	["idearmad_rome"] = HIGHEST_LEVEL, // Caliph of Europe
	["idearmad_ryazan"] = UPPER_LEVEL, // Emir of Ryazan
	["idearmad_sarkel"] = UPPER_LEVEL, // Emir of Sarkel
	["idearmad_smolensk"] = UPPER_LEVEL, // Emir of Smolensk
	["idearmad_smyrna"] = UPPER_LEVEL, // Emir of Smyrna
	["idearmad_sofia"] = UPPER_LEVEL, // Emir of Sofia
	["idearmad_stettin"] = UPPER_LEVEL, // Emir of Stettin
	["idearmad_stockholm"] = HIGHEST_LEVEL, // Caliph of Stockholm
	["idearmad_tbilisi"] = UPPER_LEVEL, // Emir of Tbilisi
	["idearmad_tenochtitlan"] = HIGHEST_LEVEL, // Caliph of the Aztecs
	["idearmad_thessalonica"] = UPPER_LEVEL, // Emir of Thessalonica
	["idearmad_thorn"] = UPPER_LEVEL, // Emir of Thorn
	["idearmad_timbuktu"] = UPPER_LEVEL, // Emir of Timbuktu
	["idearmad_tlaxcala"] = UPPER_LEVEL, // Emir of Tlaxcala
	["idearmad_toledo"] = VERY_HIGH_LEVEL, // Prince of Castilla La Mancha
	["idearmad_toulouse"] = UPPER_LEVEL, // Emir of Toulouse
	["idearmad_trebizond"] = UPPER_LEVEL, // Emir of Trebizond
	["idearmad_tripoli"] = HIGHEST_LEVEL, // Sultan of Tripoli
	["idearmad_tunis"] = HIGHEST_LEVEL, // Caliph of Tunis
	["idearmad_valencia"] = VERY_HIGH_LEVEL, // Prince of Valencia
	["idearmad_venice"] = VERY_HIGH_LEVEL, // Prince of Venice
	["idearmad_vienna"] = UPPER_LEVEL, // Emir of Ostarrichi
	["idearmad_vilnius"] = UPPER_LEVEL, // Emir of Vilnius
	["idearmad_yerevan"] = UPPER_LEVEL, // Emir of Yerevan
	["idearmad_york"] = UPPER_LEVEL, // Emir of York
	["idearmad_zagreb"] = UPPER_LEVEL, // Emir of Zagreb
	["idearmad_zaragoza"] = VERY_HIGH_LEVEL, // Prince of Zaragoza
	["rawghi_acre"] = VERY_HIGH_LEVEL, // Prince of Galilee
	["rawghi_ajaccio"] = HIGHEST_LEVEL, // King of Corse
	["rawghi_aleppo"] = UPPER_LEVEL, // Count of Aleppo
	["rawghi_alexandria"] = HIGH_LEVEL, // Duke of Alexandria
	["rawghi_algiers"] = UPPER_LEVEL, // Count of Algiers
	["rawghi_angers"] = UPPER_LEVEL, // Comte d'Anjou
	["rawghi_antioch"] = VERY_HIGH_LEVEL, // Prince of Antioch
	["rawghi_antwerp"] = HIGH_LEVEL, // Duke of Brabant
	["rawghi_baghdad"] = VERY_HIGH_LEVEL, // Prince of Baghdad
	["rawghi_bern"] = VERY_HIGH_LEVEL, // Prince of Switzerland
	["rawghi_bordeaux"] = HIGH_LEVEL, // Duc d'Aquitaine
	["rawghi_bran"] = HIGHEST_LEVEL, // King of Gyulafehervar
	["rawghi_breslau"] = HIGH_LEVEL, // Duke of Silesia
	["rawghi_bruges"] = UPPER_LEVEL, // Comte de Flandres
	["rawghi_budapest"] = HIGHEST_LEVEL, // King of Esztergom
	["rawghi_bulgar"] = HIGH_LEVEL, // Duke of Bulgar
	["rawghi_caen"] = HIGH_LEVEL, // Duke of Normandy
	["rawghi_caernarvon"] = VERY_HIGH_LEVEL, // Prince of Wales
	["rawghi_caesarea"] = HIGHEST_LEVEL, // King of Caesarea
	["rawghi_cagliari"] = HIGHEST_LEVEL, // King of Sardiny
	["rawghi_cairo"] = UPPER_LEVEL, // Count of Cairo
	["rawghi_cordoba"] = HIGH_LEVEL, // Duke of Cordoba
	["rawghi_corinth"] = VERY_HIGH_LEVEL, // Despot of Morea
	["rawghi_cracow"] = HIGH_LEVEL, // Duke of Mazovia
	["rawghi_damascus"] = VERY_HIGH_LEVEL, // Prince of Damascus
	["rawghi_dijon"] = HIGH_LEVEL, // Duc de Bourgogne
	["rawghi_durazzo"] = HIGH_LEVEL, // Duc de Durazzo
	["rawghi_edessa"] = HIGH_LEVEL, // Duke of Edessa
	["rawghi_edinburgh"] = HIGH_LEVEL, // Duke of Edinburgh
	["rawghi_florence"] = VERY_HIGH_LEVEL, // Grand Duke of Tuscany
	["rawghi_frankfurt"] = HIGH_LEVEL, // Duke of Franken
	["rawghi_gaza"] = UPPER_LEVEL, // Count of Gaza
	["rawghi_genoa"] = VERY_HIGH_LEVEL, // Doge of Genova
	["rawghi_granada"] = HIGH_LEVEL, // Duke of Granada
	["rawghi_halych"] = VERY_HIGH_LEVEL, // Grand Duke of Halych-Volhynia
	["rawghi_hamburg"] = HIGH_LEVEL, // Duke of Sachsen
	["rawghi_helsinki"] = VERY_HIGH_LEVEL, // Regent of Finland
	["rawghi_hohenstauffen"] = HIGH_LEVEL, // Duke of Schwaben
	["rawghi_iconium"] = HIGH_LEVEL, // Duke of Iconium
	["rawghi_innsbruck"] = HIGH_LEVEL, // Margrave of Tyrol
	["rawghi_jedda"] = UPPER_LEVEL, // Count of Jedda
	["rawghi_jerusalem"] = HIGHEST_LEVEL, // King of Jerusalem
	["rawghi_kiev"] = VERY_HIGH_LEVEL, // Grand Duke of Kiev
	["rawghi_leon"] = HIGH_LEVEL, // Duke of Castilla and Leon
	["rawghi_lisbon"] = HIGH_LEVEL, // Duke of Portugal
	["rawghi_london"] = HIGH_LEVEL, // Duke of Wessex
	["rawghi_magdeburg"] = HIGH_LEVEL, // Margrave of Brandenburg
	["rawghi_marrakesh"] = HIGH_LEVEL, // Duke of Marrakesh
	["rawghi_marseille"] = UPPER_LEVEL, // Comte de Provence
	["rawghi_metz"] = HIGH_LEVEL, // Duke of Lorraine
	["rawghi_miccosukee"] = VERY_HIGH_LEVEL, // Viceroy of Miccosukee
	["rawghi_moscow"] = HIGH_LEVEL, // Margrave of Moscow
	["rawghi_mosul"] = HIGH_LEVEL, // Duke of Mosul
	["rawghi_naples"] = HIGHEST_LEVEL, // King of Naples
	["rawghi_nicaea"] = HIGH_LEVEL, // Duke of Nikaias
	["rawghi_nottingham"] = UPPER_LEVEL, // Earl of Nottingham
	["rawghi_nuremburg"] = HIGH_LEVEL, // Duke of Bayern
	["rawghi_oslo"] = VERY_HIGH_LEVEL, // Regent of Norway
	["rawghi_palermo"] = UPPER_LEVEL, // Count of Palermo
	["rawghi_pamplona"] = HIGH_LEVEL, // Duke of Navarra
	["rawghi_paris"] = UPPER_LEVEL, // Comte de Paris
	["rawghi_prague"] = HIGH_LEVEL, // Duke of Bohemia
	["rawghi_ragusa"] = HIGH_LEVEL, // Duke of Ragusa
	["rawghi_rennes"] = HIGH_LEVEL, // Duc de Bretagne
	["rawghi_rheims"] = UPPER_LEVEL, // Comte de Champagne
	["rawghi_rhodes"] = HIGHEST_LEVEL, // King of Rhodes
	["rawghi_riga"] = VERY_HIGH_LEVEL, // Grand Duke of Riga
	["rawghi_ryazan"] = HIGH_LEVEL, // Duke of Ryazan
	["rawghi_sarkel"] = HIGH_LEVEL, // Duke of Sarkel
	["rawghi_smolensk"] = UPPER_LEVEL, // Count of Smolensk
	["rawghi_smyrna"] = HIGH_LEVEL, // Duke of Smyrna
	["rawghi_sofia"] = HIGHEST_LEVEL, // King of Sofia
	["rawghi_stettin"] = VERY_HIGH_LEVEL, // Archduke of Stettin
	["rawghi_stockholm"] = VERY_HIGH_LEVEL, // Regent of Sweden
	["rawghi_tenochtitlan"] = VERY_HIGH_LEVEL, // Viceroy of Mexica
	["rawghi_thessalonica"] = VERY_HIGH_LEVEL, // Despot of Thessalonikis
	["rawghi_thorn"] = UPPER_LEVEL, // Count of Marienburg
	["rawghi_timbuktu"] = UPPER_LEVEL, // Count of Mali
	["rawghi_toledo"] = HIGH_LEVEL, // Duke of Castilla La Mancha
	["rawghi_toulouse"] = UPPER_LEVEL, // Comte de Toulouse
	["rawghi_trebizond"] = HIGH_LEVEL, // Doke of Trapezountas
	["rawghi_valencia"] = HIGH_LEVEL, // Duke of Valencia
	["rawghi_vienna"] = UPPER_LEVEL, // Marshal of Austria
	["rawghi_vilnius"] = VERY_HIGH_LEVEL, // Grand Duke of Lithuania
	["rawghi_yerevan"] = HIGH_LEVEL, // Duke of Yerevan
	["rawghi_york"] = HIGH_LEVEL, // Duke of York
	["rawghi_zaragoza"] = HIGH_LEVEL, // Duke of Zaragoza
	["ren_aberdeen"] = UPPER_LEVEL, // Earl of Mar
	["ren_abydus"] = HIGH_LEVEL, // Catapan of Abydus
	["ren_adrianople"] = HIGH_LEVEL, // Catapan of Adrianople
	["ren_angora"] = HIGH_LEVEL, // Catapan of Ankara
	["ren_athens"] = HIGH_LEVEL, // Duke of Athens
	["ren_attalia"] = HIGH_LEVEL, // Catapan of Antalya
	["ren_badajoz"] = HIGH_LEVEL, // Duke of Badajoz
	["ren_bergen"] = VERY_HIGH_LEVEL, // Regent of Bergen
	["ren_bremen"] = UPPER_LEVEL, // Count of Bremen
	["ren_brindisi"] = HIGH_LEVEL, // Duke of Apulia
	["ren_buda"] = HIGHEST_LEVEL, // King of Esztergom
	["ren_burgos"] = HIGH_LEVEL, // Duke of Burgos
	["ren_connaught"] = HIGH_LEVEL, // Duke of Connaught
	["ren_cork"] = UPPER_LEVEL, // Earl of Desmond
	["ren_curonians"] = HIGH_LEVEL, // Duke of Kuldiga
	["ren_donegal"] = UPPER_LEVEL, // Count of Donegal
	["ren_dumfries"] = UPPER_LEVEL, // Count of Dumfries
	["ren_estland"] = UPPER_LEVEL, // Count of Reval
	["ren_homs"] = UPPER_LEVEL, // Emir of Homs
	["ren_kozelsk"] = HIGH_LEVEL, // Voivode of Chernihiv
	["ren_kutais"] = VERY_HIGH_LEVEL, // Prince of Imereti
	["ren_lettigallia"] = HIGH_LEVEL, // Duke of Jersika
	["ren_lubeck"] = UPPER_LEVEL, // Count of Holstein
	["ren_lund"] = VERY_HIGH_LEVEL, // Regent of Lund
	["ren_magas"] = UPPER_LEVEL, // Count of Magas
	["ren_mahdiya"] = UPPER_LEVEL, // Count of Al-Mahdiya
	["ren_malazgirt"] = VERY_HIGH_LEVEL, // Regent of Malazgirt
	["ren_mansurya"] = UPPER_LEVEL, // Count of Al-Mansurya
	["ren_medina"] = UPPER_LEVEL, // Count of Medina
	["ren_mekka"] = HIGH_LEVEL, // Duke of Mekka
	["ren_minsk"] = VERY_HIGH_LEVEL, // Prince of Minsk
	["ren_murcia"] = HIGH_LEVEL, // Duke of Murcia
	["ren_oporto"] = UPPER_LEVEL, // Count of Portus Cale
	["ren_palma"] = HIGHEST_LEVEL, // King of Mallorca
	["ren_peremyshl"] = HIGH_LEVEL, // Voivode of Ruthenia
	["ren_pest"] = UPPER_LEVEL, // Count of Pest
	["ren_preslav"] = HIGHEST_LEVEL, // Czar of the Bulgarians
	["ren_prussia"] = VERY_HIGH_LEVEL, // Regent of Konigsberg
	["ren_samandar"] = HIGHEST_LEVEL, // Khagan Bek of Khazar
	["ren_samogitia"] = HIGH_LEVEL, // Duke of Raseiniai
	["ren_sevilla"] = HIGH_LEVEL, // Duke of Medina Sidonia
	["ren_sijilmasa"] = UPPER_LEVEL, // Count of Sijilmasa
	["ren_sinope"] = HIGH_LEVEL, // Catapan of Sinope
	["ren_southampton"] = UPPER_LEVEL, // Count of Hampshire
	["ren_telavi"] = HIGH_LEVEL, // Duke of Telavi
	["ren_tmutarakan"] = VERY_HIGH_LEVEL, // Prince of Tmutarkan
	["ren_tyrus"] = VERY_HIGH_LEVEL, // Prince of Tyre
	["ren_uppsala"] = UPPER_LEVEL, // Count of Uppsala
	["ren_visby"] = UPPER_LEVEL, // Count of Visby
	["ren_wexford"] = UPPER_LEVEL, // Count of Wexford

}

//=====================================================================================

return {
	table = data,
	DEFAULT_TITLE_LEVEL
}