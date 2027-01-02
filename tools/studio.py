"""The sound of a studio for the Arabic announcer, as the English one has it. The owner compared both on 2 January 2027.
It changes nothing in the voice: DeepFilterNet (MIT and Apache 2.0) takes the noise of the room away, a light equaliser gives back what the phone's microphone lost,
and the pauses become as quiet as in the English recordings (48 dB under the speech; before, 33 to 39). The times of the lines stay as they are.
Usage: studio.py DIRECTORY [MINUTES]. Every Arabic recording in it that index.json (or its own .json) does not mark with "s" is done, the newest first."""
import concurrent.futures, glob, hashlib, json, os, shutil, subprocess, sys, tempfile, time, urllib.request
VERSION = 1
TOOL = 'https://github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-x86_64-unknown-linux-musl'
HASH = '70775e251eee44c0f2451a1e833326cf8bcbbe304d3e7cd12851e6fce72ef7da'
EAR = ('highpass=f=70,equalizer=f=230:t=q:w=1.0:g=-1.5,equalizer=f=2800:t=q:w=0.9:g=2.5,equalizer=f=5000:t=q:w=1.1:g=2,highshelf=f=6500:g=4,'
       'agate=threshold=0.014:ratio=1.8:range=0.06:attack=3:release=140:knee=4,volume=1.5dB,alimiter=limit=0.9:level=disabled')

def tool():
    f = os.path.join(tempfile.gettempdir(), 'deep-filter')
    if not os.path.exists(f):
        data = urllib.request.urlopen(TOOL, timeout=60).read()
        if hashlib.sha256(data).hexdigest() != HASH:
            raise SystemExit('deep-filter is not the file it was')
        open(f, 'wb').write(data)
        os.chmod(f, 0o755)
    return f

def length(f):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 's16le', '-ar', '8000', '-ac', '1', '-'], capture_output=True, check=True).stdout
    return len(raw) / 16000

def clean(f, filter):
    """False when anything went wrong: then the recording stays as it was."""
    with tempfile.TemporaryDirectory() as d:
        try:
            run = lambda *a: subprocess.run(a, check=True, capture_output=True, timeout=300)
            run('ffmpeg', '-loglevel', 'error', '-y', '-i', f, '-ar', '48000', '-ac', '1', d + '/a.wav')
            run(filter, '-D', '-a', '24', '-o', d + '/o', d + '/a.wav')
            run('ffmpeg', '-loglevel', 'error', '-y', '-i', d + '/o/a.wav', '-af', EAR, '-ar', '24000', '-b:a', '48k', d + '/b.mp3')
            if abs(length(d + '/b.mp3') - length(f)) > .12:
                raise ValueError('the length changed')
            shutil.move(d + '/b.mp3', f)
            return True
        except Exception as e:
            print('SKIP', os.path.basename(f), repr(e)[:200])
            return False

def main(where, minutes=5.0):
    index = os.path.join(where, 'index.json')
    whole = json.load(open(index)) if os.path.exists(index) else None
    about = whole if whole is not None else {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(where + '/ar*.json')}
    todo = [k for k in sorted(about, key=lambda k: -about[k].get('at', 0)) if k.startswith('ar') and about[k].get('s') != VERSION and os.path.exists(f'{where}/{k}.mp3')]
    if not todo:
        return print('Every Arabic recording has the sound of the studio')
    filter, began, done = tool(), time.time(), 0
    def one(k):
        return k, time.time() - began < minutes * 60 and clean(f'{where}/{k}.mp3', filter)
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        for k, ok in pool.map(one, todo):
            if ok:
                about[k]['s'] = VERSION
                done += 1
                if whole is None:
                    json.dump(about[k], open(f'{where}/{k}.json', 'w'), ensure_ascii=False)
    if whole is not None:
        json.dump(whole, open(index, 'w'), ensure_ascii=False)
    print(f'{done} of {len(todo)} recordings got the sound of the studio in {time.time() - began:.0f} seconds')

if __name__ == '__main__':
    main(sys.argv[1], *map(float, sys.argv[2:3]))
