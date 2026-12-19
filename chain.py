import hashlib
import json
import os
import time

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
CHAIN_FILE = os.path.join(DATA_DIR, "chain.json")

COIN_NAME = "MyCoin"
SYMBOL = "MYC"
BLOCK_TIME_SEC = 60          # цель: блок в минуту, как в2010
GENESIS_REWARD =1000.0      # разумное вознаграждение за блок (не 50, не10000)
HALVING_EVERY =210000       # как у bitcoin

DIFFICULTY = 4               # разумная сложность: ~несколько блоков/сек на твоём A6 (было 1 — гонка)


def sha256(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def now_iso():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def block_hash(block):
    payload = "%d|%s|%s|%d|%s" % (
        block["height"],
        block["prev_hash"],
        block["timestamp"],
        block["nonce"],
        block["coinbase"],
    )
    return sha256(payload)


def genesis_block():
    g = {
        "height": 0,
        "prev_hash": "0" * 64,
        "timestamp": "2026-12-19 00:00:00",
        "nonce": 0,
        "coinbase": "genesis",
        "reward": 0.0,
    }
    g["hash"] = block_hash(g)
    return g


def load_chain(out_file=None):
    fpath = out_file or CHAIN_FILE
    if os.path.exists(fpath):
        with open(fpath, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def save_chain(chain, out_file=None):
    fpath = out_file or CHAIN_FILE
    os.makedirs(os.path.dirname(fpath), exist_ok=True)
    tmp = fpath + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(chain, f, ensure_ascii=False, indent=2)
    os.replace(tmp, fpath)


def init_chain(out_file=None):
    chain = load_chain(out_file)
    if chain is None:
        chain = [genesis_block()]
        save_chain(chain, out_file)
    return chain


def reward_for_height(height):
    halvings = height // HALVING_EVERY
    r = GENESIS_REWARD / (2 ** halvings)
    return round(r, 8)


def mine_block(chain, coinbase, max_nonce=200000, out_file=None):
    """Соло-майнинг: ищем nonce, чтобы hash начинался с DIF(difficulty) нулей.
    difficulty=1 -> почти любой hash подходит -> блок находится за миллисекунды на CPU."""
    last = chain[-1]
    target = "0" * DIFFICULTY
    height = last["height"] +1
    ts = now_iso()
    reward = reward_for_height(height)
    base = "%d|%s|%s|" % (height, last["hash"], ts)
    for nonce in range(max_nonce + 1):
        h = sha256(base + "%d|%s" % (nonce, coinbase))
        if h.startswith(target):
            block = {
                "height": height,
                "prev_hash": last["hash"],
                "timestamp": ts,
                "nonce": nonce,
                "coinbase": coinbase,
                "reward": reward,
                "hash": h,
            }
            chain.append(block)
            save_chain(chain, out_file)
            return block
    return None


def balance_of(chain, address, confirmed_only=True):
    total = 0.0
    for b in chain:
        if b.get("coinbase") == address:
            total += float(b.get("reward", 0))
    return round(total, 8)


if __name__ == "__main__":
    chain = init_chain()
    print("%s %s — цепь: %d блоков, высота %d" % (COIN_NAME, SYMBOL, len(chain), chain[-1]["height"]))
    print("genesis:", chain[0]["hash"][:16] + "...")
    print("difficulty:", DIFFICULTY)