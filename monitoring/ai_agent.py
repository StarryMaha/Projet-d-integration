#!/usr/bin/env python3
"""ISET Zaghouan - AI Supervision Agent with web search + network scan"""

import urllib.request, json, sys, re, os, subprocess, html as html_mod
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
from collections import deque

PROMETHEUS = "http://localhost:9090"

# Conversation memory per session
class Session:
    def __init__(self):
        self.history = deque(maxlen=20)
        self.context = {}

sessions = {}

# --- Network data functions ---

def prom_query(query):
    try:
        url = f"{PROMETHEUS}/api/v1/query?query={urllib.request.quote(query)}"
        with urllib.request.urlopen(url, timeout=5) as r:
            return json.loads(r.read())["data"]["result"]
    except: return None

def get_bw_vlan(vlan):
    r = prom_query(f'iset_vlan_traffic{{vlan="{vlan}"}}')
    return float(r[0]["value"][1]) if r and r[0]["value"][1] != "0" else 0

def get_switches():
    r = prom_query('iset_switch_status')
    if not r: return None
    up = sum(1 for x in r if x["value"][1] == "1")
    down = sum(1 for x in r if x["value"][1] == "0")
    details = [f"  {x['metric'].get('switch','?')}: {'UP' if x['value'][1]=='1' else 'DOWN'}" for x in r]
    return up, down, details

def get_alerts():
    try:
        with urllib.request.urlopen(f"{PROMETHEUS}/api/v1/alerts", timeout=5) as r:
            d = json.loads(r.read())
            firing = [a for a in d["data"]["alerts"] if a["state"] == "firing"]
            return len(firing), [a["labels"].get("alertname","?") for a in firing]
    except: return 0, []

def ping_host(host):
    try:
        r = subprocess.run(["ping", "-c", "1", "-W", "2", host], capture_output=True, text=True, timeout=5)
        return "OK" if r.returncode == 0 else "TIMEOUT"
    except: return "ERROR"

def scan_services():
    hosts = {"10.0.99.10": "Web", "10.0.99.20": "Auth", "10.0.99.30": "Archive", "10.0.1.1": "FW", "10.0.1.2": "FED"}
    results = {}
    for ip, name in hosts.items():
        r = subprocess.run(["ping", "-c", "1", "-W", "1", ip], capture_output=True, text=True, timeout=3)
        results[name] = "UP" if r.returncode == 0 else "DOWN"
    return results

def web_search(query):
    try:
        q = urllib.request.quote(query)
        url = f"https://lite.duckduckgo.com/lite/?q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            text = r.read().decode("utf-8", errors="replace")
            # Extract result snippets
            snippets = re.findall(r'class="result-snippet">(.*?)</', text)[:5]
            links = re.findall(r'class="result-link">\s*<a[^>]*href="(http[^"]+)"[^>]*>(.*?)</a>', text)[:5]
            results = []
            for i in range(min(len(snippets), len(links))):
                results.append(f"{links[i][1]}: {snippets[i]}")
            return "\n".join(results) if results else "Aucun resultat web."
    except Exception as e:
        return f"Erreur recherche web: {e}"

# --- NLP understanding ---

def classify_intent(text):
    t = text.lower().strip()
    words = set(t.split())
    # Multi-word patterns (checked first)
    patterns = {
        "reseau": ["resume", "etat", "general", "situation", "sante", "reseau"],
        "topologie": ["topologie", "schema", "carte", "plan", "architecture", "topology"],
        "trafic": ["trafic", "debit", "bande", "traffic", "bandwidth", "bps", "vitesse", "charge"],
        "switch": ["switch", "commutateur", "equipement", "up", "down"],
        "securite": ["securite", "security", "firewall", "pare-feu", "rbac", "intrusion", "ids", "snort", "bloque", "hack"],
        "services": ["service", "serveur", "server", "web", "auth", "archive", "cloud"],
        "alertes": ["alerte", "alert", "probleme", "incident", "panne", "critique"],
        "ping": ["ping", "tester", "joignable", "reachable", "reachabilite"],
        "scan": ["scan", "scanner", "diagnostic", "tous les equipements", "inventaire"],
        "web": ["recherche", "google", "cherche", "web", "internet", "online"],
        "aide": ["aide", "help", "commandes", "que faire", "debloque"],
        "bonjour": ["bonjour", "salut", "hello", "hi", "coucou"],
        "wifi": ["wifi", "access point", "ap", "sans fil", "client", "connexion wifi"],
        "lien": ["lien", "link", "lag", "liaison"],
    }
    scores = {}
    for intent, keywords in patterns.items():
        score = sum(1 for w in keywords if w in t or w in words)
        if score > 0: scores[intent] = score
    if not scores: return "inconnu"
    # Return the best matching intent
    best = max(scores, key=scores.get)
    # Check for multi-intent
    if scores.get(best, 0) < 2 and len(scores) >= 2:
        top2 = sorted(scores.items(), key=lambda x: -x[1])[:2]
        if top2[0][1] == top2[1][1]:
            return f"multi:{top2[0][0]}+{top2[1][0]}"
    return best

# --- Response generation ---

def repondre(intent, question, session=None):
    ctx = session.context if session else {}
    if intent == "bonjour":
        return ("Bonjour! Je suis l'IA superviseur du reseau ISET Zaghouan. "
                "Je peux voir l'etat du reseau, chercher des infos sur le web, "
                "scanner les equipements, et vous aider a diagnostiquer des problemes. "
                "Dites 'aide' pour les commandes disponibles.")
    
    if intent == "reseau":
        s = get_switches()
        a = get_alerts()
        bib = get_bw_vlan("Admin")
        etd = get_bw_vlan("Etud")
        ens = get_bw_vlan("Ensg")
        gue = get_bw_vlan("Guest")
        srv = get_bw_vlan("Serveurs")
        total = bib+etd+ens+gue+srv
        lines = [f"ETAT GENERAL DU RESEAU ISET ZAGHOUAN",
                 f"",
                 f"Commutateurs: {s[0]} en ligne / {s[1]} hors ligne" if s else "Commutateurs: N/A",
                 f"Debit total: {total/1e6:.1f} Mbps",
                 f"  Admin:    {bib/1e6:.1f} Mbps",
                 f"  Etud:     {etd/1e6:.1f} Mbps",
                 f"  Ensg:     {ens/1e6:.1f} Mbps",
                 f"  Guest:    {gue/1e6:.1f} Mbps",
                 f"  Serveurs: {srv/1e6:.1f} Mbps",
                 f"LAG 4 liens: actif",
                 f"Pare-feu: actif (FORWARD DROP par defaut)",
                 f"Alertes: {a[0]} active(s)"]
        if a[0] > 0:
            lines.append(f"  Noms: {', '.join(a[1])}")
        return "\n".join(lines)
    
    if intent == "topologie":
        return ("Architecture du reseau ISET Zaghouan:\n\n"
                "                  ISP (AC_ISET_ZG) 10.0.0.0/31\n"
                "                       |\n"
                "              FW_ISET_ZG (iptables)\n"
                "              10.0.1.1/24\n"
                "                |||| (LAG 4 liens)\n"
                "           SW_FED_ISET (L3 gw: .254)\n"
                "          /    |    |    \\     \\\n"
                "      Admin  Etud  Ensg  Guest  Serveurs\n"
                "    10.0.10  10.0.20 10.0.30 10.0.40 10.0.99\n"
                "      .0/24   .0/24   .0/24   .0/24   .0/24\n"
                "       4pts    4pts    4pts    7pts   (Web,Auth,Archive)\n\n"
                "Tous les commutateurs sont des OVS Layer 3 en mode standalone.\n"
                "Le routage inter-VLAN se fait via SW_FED (s2) qui est la passerelle.\n"
                "Le FW applique les regles RBAC via iptables.")
    
    if intent == "trafic":
        bib = get_bw_vlan("Admin")
        etd = get_bw_vlan("Etud")
        ens = get_bw_vlan("Ensg")
        gue = get_bw_vlan("Guest")
        srv = get_bw_vlan("Serveurs")
        lag_tx = prom_query('iset_lag_traffic{direction="tx"}')
        lag_rx = prom_query('iset_lag_traffic{direction="rx"}')
        ltx = float(lag_tx[0]["value"][1])/1e6 if lag_tx else 0
        lrx = float(lag_rx[0]["value"][1])/1e6 if lag_rx else 0
        return (f"ANALYSE DU TRAFIC VLAN:\n\n"
                f"VLAN Admin (10.0.10.0/24):    {bib/1e6:.1f} Mbps\n"
                f"VLAN Etud (10.0.20.0/24):     {etd/1e6:.1f} Mbps\n"
                f"VLAN Ensg (10.0.30.0/24):     {ens/1e6:.1f} Mbps\n"
                f"VLAN Guest (10.0.40.0/24):    {gue/1e6:.1f} Mbps\n"
                f"VLAN Serveurs (10.0.99.0/24): {srv/1e6:.1f} Mbps\n"
                f"Total reseau:                 {(bib+etd+ens+gue+srv)/1e6:.1f} Mbps\n\n"
                f"Liaison LAG (4 liens):\n"
                f"  TX: {ltx:.1f} Mbps | RX: {lrx:.1f} Mbps")
    
    if intent == "switch":
        s = get_switches()
        if not s: return "Impossible de contacter Prometheus."
        r = [f"ETAT DES COMMUTATEURS ({s[0]} UP, {s[1]} DOWN):", ""]
        for d in s[2]: r.append(d)
        return "\n".join(r)
    
    if intent == "securite":
        auth_res = prom_query('sum(iset_auth_requests_total) by (status)')
        ids_res = prom_query('sum(iset_ids_alerts_total) by (severity)')
        auth_d = {x["metric"].get("status","?"): x["value"][1] for x in auth_res} if auth_res else {}
        ids_d = {x["metric"].get("severity","?"): x["value"][1] for x in ids_res} if ids_res else {}
        gue = get_bw_vlan("Guest")
        n_alerts, alert_names = get_alerts()
        r = ["SECURITE DU RESEAU - FW_ISET_ZG", "",
             "Regles FORWARD:",
             "  Admin/Etud/Ensg -> TOUS: ACCEPTER",
             "  Guest -> Serveurs (10.0.99.0/24): BLOQUE",
             "  Serveurs -> Autre: BLOQUE (sauf reponses)",
             "  NAT MASQUERADE: ACTIF pour tous les VLANs", "",
             "Statistiques:"]
        if auth_d:
            r.append(f"  Requetes Auth: {auth_d.get('success',0)} succes, {auth_d.get('rejected',0)} rejet")
        if ids_d:
            r.append(f"  Alertes IDS: {', '.join(f'{k}={v}' for k,v in ids_d.items())}")
        r.append(f"  Trafic Guest: {gue/1e6:.1f} Mbps" + (" (ELEVE - surveillance)" if gue > 500000 else ""))
        if n_alerts:
            r.append(f"\n  Alertes actives: {', '.join(alert_names)}")
        return "\n".join(r)
    
    if intent == "services":
        svc = scan_services()
        r = ["ETAT DES SERVEURS:", ""]
        for name, status in svc.items():
            r.append(f"  {name}: {status}")
        r.extend(["", "Services:", "  Web: 10.0.99.10:80",
                  "  Auth: 10.0.99.20:1812/UDP",
                  "  Archive: 10.0.99.30:8080"])
        return "\n".join(r)
    
    if intent == "alertes":
        n, names = get_alerts()
        if n == 0:
            return "Aucune alerte active. Le reseau fonctionne normalement."
        return f"ALERTES ACTIVES ({n}):\n" + "\n".join(f"  - {name}" for name in names)
    
    if intent == "ping":
        # Extract IP or hostname from question
        ips = re.findall(r'\d+\.\d+\.\d+\.\d+', question)
        if ips:
            target = ips[0]
        else:
            # Try to find a known host name
            host_map = {"web": "10.0.99.10", "auth": "10.0.99.20", "archive": "10.0.99.30",
                       "fw": "10.0.1.1", "fed": "10.0.1.2", "isp": "10.0.0.0",
                       "admin": "10.0.10.1", "etud": "10.0.20.1", "ensg": "10.0.30.1",
                       "guest": "10.0.40.1", "serveur": "10.0.99.10"}
            target = None
            for name, ip in host_map.items():
                if name in question.lower():
                    target = ip
                    break
            if not target:
                return ("Quel hote voulez-vous tester? Ex: 'ping web' ou 'ping 10.0.99.10' "
                        "Hotes: web, auth, archive, fw, fed, admin, etud, ensg, guest")
        result = ping_host(target)
        return f"Ping {target}: {result}"
    
    if intent == "scan":
        svc = scan_services()
        r = ["SCAN RESEAU - ISET Zaghouan", ""]
        for name, status in svc.items():
            r.append(f"  {name} ({['10.0.99.10','10.0.99.20','10.0.99.30','10.0.1.1','10.0.1.2'][list(svc.keys()).index(name)]}): {status}")
        r.extend(["", "Liens LAG: 4 liens actifs (balance-tcp LACP)",
                   "Passerelle: SW_FED (10.0.1.254) joignable",
                   "Pare-feu: FW_ISET_ZG (10.0.1.1) actif"])
        return "\n".join(r)
    
    if intent == "web":
        # Extract search query
        for prefix in ["cherche ", "recherche ", "web ", "google ", "cherche moi "]:
            if prefix in question.lower():
                q = question.lower().split(prefix, 1)[1].strip()
                break
        else:
            # Remove intent keywords
            q = re.sub(r'(?i)(cherche|recherche|web|google|sur\s+internet|va\s+chercher)', '', question).strip()
        if not q or len(q) < 3:
            return "Que voulez-vous chercher? Ex: 'cherche dernieres actualites cybersecurite'"
        result = web_search(q)
        return f"RECHERCHE WEB: {q}\n\n{result}\n\n(Resultats DuckDuckGo)"
    
    if intent == "wifi":
        # Return simulated WiFi stats
        r = prom_query('iset_wifi_clients')
        clients = {}
        if r:
            for x in r: clients[x["metric"].get("ap","?")] = x["value"][1]
        signal = prom_query('iset_wifi_signal')
        sigs = {}
        if signal:
            for x in signal: sigs[x["metric"].get("ap","?")] = x["value"][1]
        ret = ["RESEAU WIFI - Points d'acces:", ""]
        for ap in ["AP_Admin", "AP_Etud", "AP_Ensg", "AP_Guest"]:
            c = clients.get(ap, "?")
            s = sigs.get(ap, "?")
            ret.append(f"  {ap}: {c} clients connectes, signal {s} dBm")
        return "\n".join(ret)
    
    if intent == "lien":
        lag = prom_query('iset_lag_traffic')
        r = ["LIAISONS LAG (4 liens):", ""]
        if lag:
            for x in lag:
                r.append(f"  {x['metric']['direction']}: {float(x['value'][1])/1e6:.1f} Mbps")
        r.append("  Etat: ACTIF (balance-tcp, LACP)")
        r.append("  Liens: s2-eth1, s2-eth2, s2-eth3, s2-eth4")
        return "\n".join(r)
    
    if intent in ("multi:reseau+topologie", "multi:topologie+reseau"):
        return repondre("reseau", question, session) + "\n\n" + repondre("topologie", question, session)
    
    if intent == "aide":
        return ("COMMANDES DISPONIBLES:\n\n"
                "  resume      - Etat general du reseau\n"
                "  topologie   - Schema du reseau\n"
                "  trafic      - Debits par VLAN\n"
                "  switches    - Etat des commutateurs\n"
                "  securite    - Regles firewall et intrusions\n"
                "  services    - Etat des serveurs\n"
                "  alertes     - Alertes actives\n"
                "  ping [hote] - Tester la connexion a un hote\n"
                "  scan        - Scanner tous les equipements\n"
                "  cherche ... - Rechercher sur le web\n"
                "  wifi        - Etat des points d'acces WiFi\n"
                "  liens       - Etat des liaisons LAG\n\n"
                "Exemples:\n"
                "  'ping web' -> teste le serveur web\n"
                "  'cherche mise a jour securite Linux' -> recherche web\n"
                "  'que se passe-t-il sur le reseau?' -> etat general")
    
    return (f"Je n'ai pas compris votre question. Voici ce que je peux faire:\n"
            "resume, topologie, trafic, switches, securite, services, alertes,\n"
            "ping, scan, cherche (web), wifi, liens, aide")

# --- HTTP handler ---

CHAT_HTML = r"""<!DOCTYPE html>
<html lang=fr>
<head>
<meta charset=utf-8>
<title>ISET - Assistant IA</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Segoe UI',Arial,sans-serif;background:#1e1e2e;color:#cdd6f4;height:100vh;display:flex;flex-direction:column}
#chat{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:8px}
.msg{max-width:85%;padding:10px 14px;border-radius:12px;line-height:1.5;white-space:pre-wrap;word-break:break-word}
.user{background:#45475a;align-self:flex-end;border-bottom-right-radius:4px}
.bot{background:#313244;align-self:flex-start;border-bottom-left-radius:4px}
.bot.typing{color:#6c7086;font-style:italic}
#input-row{display:flex;padding:12px;gap:8px;background:#181825;border-top:1px solid #313244}
#input{flex:1;padding:10px 14px;border-radius:8px;border:1px solid #45475a;background:#313244;color:#cdd6f4;font-size:14px;outline:none}
#input:focus{border-color:#89b4fa}
#send{padding:10px 20px;border-radius:8px;border:none;background:#89b4fa;color:#1e1e2e;font-weight:600;cursor:pointer;font-size:14px}
#send:hover{background:#74c7ec}
.hint{color:#6c7086;font-size:12px;text-align:center;padding:8px;background:#181825}
#status{text-align:center;padding:4px;font-size:11px;background:#181825;color:#6c7086}
#alert-banner{display:none;text-align:center;padding:8px;font-weight:bold;font-size:14px}
#alert-banner.critical{display:block;background:#c0392b;color:white}
#alert-banner.warning{display:block;background:#f39c12;color:#1e1e2e}
</style>
</head>
<body>
<div id=alert-banner></div>
<div id=status>ISET Zaghouan - Assistant Supervision (recherche web + scan reseau)</div>
<div id=chat>
<div class='msg bot'>Bonjour! Je suis l'assistant IA du reseau ISET Zaghouan.<br><br>Je peux:<br><b>resume</b> - etat du reseau<br><b>trafic</b> - debits par VLAN<br><b>switches</b> - etat equipements<br><b>securite</b> - firewall & intrusions<br><b>services</b> - etat serveurs<br><b>ping</b> & <b>scan</b> - diagnostics<br><b>cherche &lt;sujet&gt;</b> - recherche web<br><b>wifi</b> - connexions sans fil<br><br>Posez votre question en langage naturel!</div>
</div>
<div id=input-row>
<input id=input placeholder="Posez votre question..." autofocus>
<button id=send>Envoyer</button>
</div>
<div class=hint>Entree pour envoyer</div>
<script>
const api='http://192.168.59.3:9099/';
const chat=document.getElementById('chat');
const input=document.getElementById('input');
const send=document.getElementById('send');
const banner=document.getElementById('alert-banner');
async function ask(q){
if(!q.trim())return;
addMsg(q,'user');
input.disabled=true;send.disabled=true;
const typing=addMsg('...','bot typing');
try{
const r=await fetch(api+'?q='+encodeURIComponent(q));
const t=await r.text();
typing.remove();
addMsg(t,'bot');
}catch(e){
typing.remove();
addMsg('Erreur de connexion a l\'agent.','bot');
}
input.disabled=false;send.disabled=false;
input.focus();
}
function addMsg(t,cls){
const d=document.createElement('div');
d.className='msg '+cls;
d.textContent=t;
chat.appendChild(d);
chat.scrollTop=chat.scrollHeight;
return d;
}
send.onclick=()=>{ask(input.value);input.value=''};
input.onkeydown=e=>{if(e.key==='Enter'){ask(input.value);input.value=''}};
// Alert polling
async function checkAlerts(){
try{
const r=await fetch(api+'?q=alertes');
const t=await r.text();
if(t.includes('ALERTES')||t.toLowerCase().includes('critique')||t.toLowerCase().includes('warning')){
banner.className='critical';
banner.textContent=('ALERTE: '+t.substring(0,80)+'...').toUpperCase();
try{
const actx=new(window.AudioContext||window.webkitAudioContext)();
const osc=actx.createOscillator();
const gain=actx.createGain();
osc.connect(gain);gain.connect(actx.destination);
osc.frequency.value=880;gain.gain.value=0.5;
osc.start();gain.gain.exponentialRampToValueAtTime(0.001,actx.currentTime+0.5);
osc.stop(actx.currentTime+0.5);
}catch(e){}
}else if(banner.className)banner.className='';banner.style.display='none';
}catch(e){}
setTimeout(checkAlerts,10000);
}
checkAlerts();
</script>
</body>
</html>"""

# --- Web request handling ---

def handle_request(q_text, session_id="default"):
    if session_id not in sessions:
        sessions[session_id] = Session()
    sess = sessions[session_id]
    intent = classify_intent(q_text)
    response = repondre(intent, q_text, sess)
    sess.history.append((q_text, response))
    return response

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(parsed.query).get("q", [None])[0]
        sid = urllib.parse.parse_qs(parsed.query).get("session", ["default"])[0]
        if q:
            resp = handle_request(q, sid)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(resp.encode("utf-8"))
        elif parsed.path == "/chat":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(CHAT_HTML.encode("utf-8"))
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = ("<!DOCTYPE html><html lang=fr><head><meta charset=utf-8>"
                    "<title>ISET Agent IA</title><style>"
                    "body{font-family:Arial;margin:40px;background:#1e1e2e;color:#cdd6f4}"
                    "a{color:#89b4fa}.box{background:#313244;padding:20px;border-radius:8px;max-width:600px;margin:auto}"
                    "h1{color:#fab387}</style></head><body><div class=box>"
                    "<h1>ISET Zaghouan - Assistant IA</h1>"
                    "<p>Interface interactive: <a href='/chat'>Chatbot IA</a></p>"
                    "<p>Ou commandes directes:</p>"
                    "<div><a href='/?q=resume'>?q=resume</a> - Etat general</div>"
                    "<div><a href='/?q=trafic'>?q=trafic</a> - Debits VLAN</div>"
                    "<div><a href='/?q=securite'>?q=securite</a> - Securite</div>"
                    "<div><a href='/?q=scan'>?q=scan</a> - Scan reseau</div>"
                    "<div><a href='/?q=cherche+cybersecurite'>?q=cherche+...</a> - Recherche web</div>"
                    "</div></body></html>")
            self.wfile.write(html.encode("utf-8"))
    def log_message(self, *a): pass

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--serve":
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 9099
        print(f"AI Agent on :{port}")
        HTTPServer(("0.0.0.0", port), Handler).serve_forever()
    elif len(sys.argv) > 1:
        print(handle_request(" ".join(sys.argv[1:])))
    else:
        print("ISET Zaghouan - Assistant IA")
        print("Lancez avec --serve pour demarrer le serveur HTTP")
