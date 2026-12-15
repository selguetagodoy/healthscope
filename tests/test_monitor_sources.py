import sys
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import monitor_sources


class MonitorSourceTests(unittest.TestCase):
    def test_rss_records_are_normalized_and_stay_pending(self):
        xml = b'''<?xml version="1.0"?><rss><channel><item><title>Noticia &amp; salud</title><link>https://minsal.cl/noticia/?utm=feed</link><pubDate>Mon, 23 Nov 2026 14:50:23 +0000</pubDate><description>&lt;p&gt;Texto p&amp;uacute;blico&lt;/p&gt;</description></item></channel></rss>'''
        source = {"id": "minsal-news", "name": "MINSAL", "category": "actualidad"}
        fixed_now = datetime(2026, 11, 24, 12, tzinfo=timezone.utc)
        records = monitor_sources.parse_rss(xml, source, fixed_now)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["date"], "2026-11-23")
        self.assertEqual(records[0]["url"], "https://minsal.cl/noticia")
        self.assertEqual(records[0]["status"], "Pendiente de revisión")
        self.assertEqual(records[0]["title"], "Noticia & salud")

    def test_rss_filter_and_markup(self):
        xml = b'<rss><channel><item><title>Compra de medicamentos</title><link>https://example.org/1</link><pubDate>Mon, 23 Nov 2026 14:50:23 +0000</pubDate></item><item><title>Compra de automoviles</title><link>https://example.org/2</link><pubDate>Mon, 23 Nov 2026 14:50:23 +0000</pubDate></item></channel></rss>'
        source = {"id":"test", "name":"Test", "keywords":["medicamento"]}
        records = monitor_sources.parse_rss(xml, source, datetime(2026,11,24,tzinfo=timezone.utc))
        self.assertEqual(len(records), 1)
        self.assertEqual(monitor_sources.strip_markup("<style>noise</style><p>Texto</p><script>noise</script>"), "Texto")

    def test_alert_table_extracts_official_article_link(self):
        html = b'''<table><tr><td>16-11-2026</td><td>Falsificados</td><td>Farmaceutico</td><td>Alerta de producto</td><td><a href="https://www.ispch.gob.cl/alerta/producto/">Publicacion ISP</a></td></tr></table>'''
        source = {"id": "isp-alertas", "name": "ISP", "category": "farmaceutico"}
        fixed_now = datetime(2026, 11, 24, 12, tzinfo=timezone.utc)
        records = monitor_sources.parse_isp_alerts(html, source, fixed_now)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["date"], "2026-11-16")
        self.assertEqual(records[0]["url"], "https://www.ispch.gob.cl/alerta/producto")

    def test_canonical_url_strips_tracking_and_rejects_non_https(self):
        self.assertEqual(monitor_sources.canonical_url("https://EXAMPLE.org/a/?utm_source=x#top"), "https://example.org/a")
        self.assertEqual(monitor_sources.canonical_url("http://example.org/a"), "")
        self.assertEqual(monitor_sources.canonical_url("https://example.org/doc?id=123&utm_source=feed"), "https://example.org/doc?id=123")
        self.assertNotEqual(monitor_sources.canonical_url("https://example.org/doc?id=123"), monitor_sources.canonical_url("https://example.org/doc?id=456"))

    def test_fallback_after_invalid_feed_and_partial_coverage(self):
        source = {"id":"valid", "name":"Valid", "automated":True, "monitor_url":"https://example.org/bad", "fallback_urls":["https://example.org/good"], "monitor_format":"rss"}
        failed = {"id":"failed", "name":"Failed", "automated":True, "monitor_url":"https://example.org/fail", "monitor_format":"rss"}
        xml = b'<rss><channel><item><title>Salud</title><link>https://example.org/news</link><pubDate>Mon, 23 Nov 2026 14:50:23 +0000</pubDate></item></channel></rss>'
        def read(path, default):
            return [source, failed] if path.name == "sources.json" else default
        def fetch(url):
            if url.endswith("/good"):
                return 200, xml
            return 200, b'<html/>'
        with patch.object(monitor_sources, "read_json", side_effect=read), patch.object(monitor_sources, "fetch_url", side_effect=fetch):
            pending, result = monitor_sources.collect(datetime(2026, 11, 24, 12, tzinfo=timezone.utc))
        self.assertEqual(len(pending), 1)
        self.assertEqual(result["sources"][0]["resolved_url"], "https://example.org/good")
        self.assertEqual(result["coverage"]["state"], "partial")
        self.assertEqual(result["coverage"]["failed"], 1)

    def test_supersalud_dated_news_only(self):
        html = b'<a href="/noticias/2026/11/isapres"><span>26/11/2026</span><h3>Resultados Isapres</h3><span>Leer noticia</span></a><a href="/noticias/2026/11/undated">Sin fecha</a><a href="https://example.org/noticias/2026/11/other">26/11/2026 Falso</a>'
        source = {"id":"supersalud-noticias","name":"Superintendencia","monitor_url":"https://www.superdesalud.gob.cl/noticias/"}
        rows = monitor_sources.parse_supersalud_news(html, source, datetime(2026,12,15,tzinfo=timezone.utc))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Resultados Isapres")
        self.assertEqual(rows[0]["date"], "2026-11-26")
        self.assertEqual(rows[0]["status"], "Pendiente de revisión")
        with self.assertRaises(ValueError):
            monitor_sources.parse_supersalud_news(b"<html/>", source)

    def test_schedule_window_uses_santiago_daylight_time(self):
        summertime = datetime(2026, 11, 24, 11, 0, tzinfo=timezone.utc)
        wintertime = datetime(2026, 6, 24, 12, 0, tzinfo=timezone.utc)
        self.assertTrue(monitor_sources.in_santiago_cut_window(summertime))
        self.assertTrue(monitor_sources.in_santiago_cut_window(wintertime))
        self.assertFalse(monitor_sources.in_santiago_cut_window(datetime(2026, 11, 24, 12, 30, tzinfo=timezone.utc)))


if __name__ == "__main__":
    unittest.main()
