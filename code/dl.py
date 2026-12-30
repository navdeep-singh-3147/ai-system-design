import hashlib, os, random, tempfile
from concurrent.futures import ThreadPoolExecutor
random.seed(1)
CHUNK = 64
BLOB  = random.randbytes(1000)                               # stands in for a weight file
MANIFEST = {"size": len(BLOB), "chunks": [hashlib.sha256(BLOB[i:i+CHUNK]).hexdigest()
                                          for i in range(0, len(BLOB), CHUNK)]}
fetched = []
def fetch(i, corrupt):                                       # an HTTP range request in real life
    fetched.append(i)
    data = BLOB[i*CHUNK:(i+1)*CHUNK]
    return b"?" * len(data) if i in corrupt and fetched.count(i) == 1 else data

def good(path, i):
    with open(path, "rb") as f:
        f.seek(i * CHUNK); return hashlib.sha256(f.read(CHUNK)).hexdigest() == MANIFEST["chunks"][i]

def download(path, stop_after=None, corrupt=()):
    part = path + ".part"
    if not os.path.exists(part):
        with open(part, "wb") as f: f.truncate(MANIFEST["size"])      # reserve the space
    todo = [i for i in range(len(MANIFEST["chunks"])) if not good(part, i)]
    print(f"{len(todo)} chunks to fetch")
    def one(i):
        for attempt in range(3):
            data = fetch(i, corrupt)
            if hashlib.sha256(data).hexdigest() == MANIFEST["chunks"][i]:
                with open(part, "r+b") as f: f.seek(i * CHUNK); f.write(data)
                return
            print(f"  chunk {i} failed its hash, fetching again")
        raise IOError(i)
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, todo[:stop_after]))
    if stop_after: return print("  process killed")
    os.replace(part, path)                                   # atomic: the file appears whole or not at all
    print("  complete:", open(path, "rb").read() == BLOB)

with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "model.safetensors")
    download(p, stop_after=10)
    download(p, corrupt={12})
