"""Génère les enregistrements audio de l'app avec Google Cloud Text-to-Speech.

Usage :
  node tools/collect_texts.js          # liste des textes -> tools/texts.json
  python3 tools/make_audio.py          # crée les mp3 manquants, supprime les inutiles, écrit audio/list.js
  python3 tools/make_audio.py --voices # liste les voix nl-NL disponibles

Clé : variable GOOGLE_TTS_API_KEY, ou en-tête X-Goog-Api-Key ajouté par le proxy (Network secrets).
Chaque fichier s'appelle audio/<id>.mp3, id = FNV-1a 32 bits du texte (même calcul que fnv() dans index.html).
"""
import base64, json, os, sys, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, 'audio')
VOICE = os.environ.get('NL_TTS_VOICE', 'nl-NL-Chirp3-HD-Charon')
MIN_BYTES = 2000
API = 'https://texttospeech.googleapis.com/v1/'


def fnv(t):
    h = 0x811c9dc5
    b = t.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h ^= b[i] | (b[i + 1] << 8)
        h = (h * 0x01000193) & 0xffffffff
    return '%08x' % h


def call(path, body=None):
    headers = {'Content-Type': 'application/json'}
    key = os.environ.get('GOOGLE_TTS_API_KEY')
    if key:
        headers['X-Goog-Api-Key'] = key
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None, headers=headers)
    for attente in (0, 5, 15, 30, 60, 60, 60):
        time.sleep(attente)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:500]
            # Quota par minute dépassé (429) ou erreur passagère : on attend et on réessaie.
            if e.code not in (429, 500, 503):
                sys.exit('Erreur Google %s : %s' % (e.code, msg))
    sys.exit('Erreur Google : quota toujours dépassé, réessayer plus tard.')


def main():
    if '--voices' in sys.argv:
        for v in call('voices?languageCode=nl-NL')['voices']:
            print(v['name'], v['ssmlGender'])
        return
    texts = json.load(open(os.path.join(ROOT, 'tools', 'texts.json')))
    ids = {}
    for t in texts:
        i = fnv(t)
        if i in ids and ids[i] != t:
            sys.exit('Collision FNV : %r / %r' % (ids[i], t))
        ids[i] = t
    os.makedirs(AUDIO, exist_ok=True)
    # Un mp3 de moins de 2 Ko est un enregistrement raté (Chirp 3 rend parfois du silence
    # pour un mot très court) : on le refait.
    have = {f[:-4] for f in os.listdir(AUDIO) if f.endswith('.mp3') and os.path.getsize(os.path.join(AUDIO, f)) >= MIN_BYTES}
    todo = [i for i in ids if i not in have]
    print('%d textes, %d à générer (%d caractères), voix %s' % (len(ids), len(todo), sum(len(ids[i]) for i in todo), VOICE))
    for n, i in enumerate(todo, 1):
        for essai in range(8):
            r = call('text:synthesize', {
                'input': {'text': ids[i]},
                'voice': {'languageCode': 'nl-NL', 'name': VOICE},
                'audioConfig': {'audioEncoding': 'MP3', 'sampleRateHertz': 24000},
            })
            mp3 = base64.b64decode(r['audioContent'])
            if len(mp3) >= MIN_BYTES:
                break
        else:
            print('Attention : enregistrement suspect (trop court) pour %r' % ids[i])
        open(os.path.join(AUDIO, i + '.mp3'), 'wb').write(mp3)
        if n % 25 == 0:
            print(n, '/', len(todo))
    for i in {f[:-4] for f in os.listdir(AUDIO) if f.endswith('.mp3')} - set(ids):
        os.remove(os.path.join(AUDIO, i + '.mp3'))
    with open(os.path.join(AUDIO, 'list.js'), 'w') as f:
        f.write('// Généré par tools/make_audio.py : enregistrements disponibles (voix %s).\n' % VOICE)
        f.write('window.NL_AUDIO=new Set(%s);\n' % json.dumps(sorted(ids)))
    print('ok')


if __name__ == '__main__':
    main()
