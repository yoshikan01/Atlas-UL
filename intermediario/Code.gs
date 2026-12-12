/**
 * Intermediario de Atlas UL · Biblioteca Universidad de la Libertad
 *
 * Guarda los tokens de INEGI y Banco de México fuera de la página web.
 * Atlas UL le pide los datos a este script y el script los consulta con los tokens.
 *
 * Los tokens NO van en este código. Se guardan en:
 *   Configuración del proyecto (engrane) → Propiedades de la secuencia de comandos
 *     INEGI_TOKEN   = tu token del INEGI
 *     BANXICO_TOKEN = tu token del Banco de México
 *
 * Implementar → Nueva implementación → Aplicación web
 *   Ejecutar como: Yo · Quién tiene acceso: Cualquier usuario
 */

var INEGI_BASE = 'https://www.inegi.org.mx/app/api/indicadores/desarrolladores/jsonxml/';
var BANXICO_BASE = 'https://www.banxico.org.mx/SieAPIRest/service/v1/';

// Solo se permiten estas consultas (evita que alguien use el script para otra cosa)
var RUTA_INEGI = /^(INDICATOR\/[0-9,]+\/es\/[0-9]{1,10}\/(true|false)\/(BISE|BIE)\/2\.0|CL_INDICATOR\/(null|[0-9]+)\/es\/(BISE|BIE)\/2\.0)$/;
var RUTA_BANXICO = /^series\/[A-Z0-9]+(,[A-Z0-9]+)*\/datos(\/oportuno|\/\d{4}-\d{2}-\d{2}\/\d{4}-\d{2}-\d{2})$/;

function doGet(e) {
  var p = (e && e.parameter) || {};
  var api = String(p.api || '');
  var path = String(p.path || '');
  var props = PropertiesService.getScriptProperties();
  var url, opciones = { muteHttpExceptions: true }, minutos;

  if (api === 'ping') {
    return salida({ ok: true, inegi: !!props.getProperty('INEGI_TOKEN'), banxico: !!props.getProperty('BANXICO_TOKEN') });
  }
  if (api === 'inegi') {
    if (!RUTA_INEGI.test(path)) return salida({ error: 'Ruta no permitida' });
    var ti = props.getProperty('INEGI_TOKEN');
    if (!ti) return salida({ error: 'Falta INEGI_TOKEN en las propiedades del script' });
    url = INEGI_BASE + path + '/' + ti + '?type=json';
    minutos = 360;
  } else if (api === 'banxico') {
    if (!RUTA_BANXICO.test(path)) return salida({ error: 'Ruta no permitida' });
    var tb = props.getProperty('BANXICO_TOKEN');
    if (!tb) return salida({ error: 'Falta BANXICO_TOKEN en las propiedades del script' });
    url = BANXICO_BASE + path + '?mediaType=json';
    opciones.headers = { 'Bmx-Token': tb };
    minutos = 60;
  } else {
    return salida({ error: 'API no válida' });
  }

  // Caché de Google: respuestas repetidas no gastan consultas de INEGI/Banxico
  var cache = CacheService.getScriptCache();
  var clave = Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.MD5, api + '|' + path));
  var guardado = cache.get(clave);
  if (guardado) return ContentService.createTextOutput(guardado).setMimeType(ContentService.MimeType.JSON);

  var r;
  try { r = UrlFetchApp.fetch(url, opciones); }
  catch (err) { return salida({ error: 'No se pudo consultar la fuente: ' + err }); }
  var texto = JSON.stringify({ s: r.getResponseCode(), b: r.getContentText() });
  if (r.getResponseCode() === 200 && texto.length < 95000) {
    try { cache.put(clave, texto, minutos * 60); } catch (err) {}
  }
  return ContentService.createTextOutput(texto).setMimeType(ContentService.MimeType.JSON);
}

function salida(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
