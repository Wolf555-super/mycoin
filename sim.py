import hashlib
import json
import os
import random
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain

PEERS = 5                       # сколько «чужих» узлов имитируем на твоём ноуте
NODE_PORTS = [8821,8822,8823, 8824,8825]
MINE_INTERVAL_SEC =0        # каждый узел постоянно майнит (difficulty=1)
SIM_DIFFICULTY = 5            # разумная сложность для сети: блок ~раз в секунды на узел


def node_dir(i):
    return os.path.join(chain.DATA_DIR, "node%d" % i)


def node_chain_file(i):
    return os.path.join(node_dir(i), "chain.json")


def node_addr(i):
    d = node_dir(i)
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, "address.txt")
    if os.path.exists(f):
        with open(f, "r", encoding="utf-8") as fh:
            a = fh.read().strip()
        if a:
            return a
    a = "MYC_" + hashlib.sha256(("mycoin-sim%d" % i).encode()).hexdigest()[:26]
    with open(f, "w", encoding="utf-8") as fh:
        fh.write(a)
    return a


def load_chain(i):
    cf = node_chain_file(i)
    c = chain.load_chain(cf)
    if c is None:
        c = [chain.genesis_block()]
        chain.save_chain(c, cf)
    return c


def save_chain(i, chain_data):
    cf = node_chain_file(i)
    chain.save_chain(chain_data, cf)


def valid_block(prev, block):
    """Проверка блока: prev_hash совпадает, hash соответствует сложности, высота = prev+1."""
    if block.get("height") != prev["height"] + 1:
        return False
    if block.get("prev_hash") != prev["hash"]:
        return False
    if not block.get("hash", "").startswith("0" * chain.DIFFICULTY):
        return False
    return True


def valid_chain(chain_data):
    """Полная проверка цепи от генезиса: связность, высоты, сложность каждого блока."""
    if not chain_data or chain_data[0]["height"] != 0:
        return False
    prev = chain_data[0]
    for b in chain_data[1:]:
        if not valid_block(prev, b):
            return False
        prev = b
    return True


class SimNode:
    def __init__(self, i, peers):
        self.i = i
        self.addr = node_addr(i)
        self.chain = load_chain(i)
        self.peers = peers          # список других SimNode
        self.lock = threading.Lock()
        self.mined =0
        self.stopped = False

    def broadcast(self, block):
        for p in self.peers:
            try:
                p.receive_block(self.i, block)
            except Exception:
                pass

    def adopt_longer_chain(self):
        """Reorg: если у пира цепь длиннее и валидна от генезиса — заменяем свою на неё."""
        with self.lock:
            my_len = len(self.chain)
            best = self.chain
            for p in self.peers:
                try:
                    with p.lock:
                        cand = p.chain
                    if len(cand) > len(best) and valid_chain(cand):
                        best = cand
                except Exception:
                    pass
            if best is not self.chain:
                self.chain = list(best)
                save_chain(self.i, self.chain)
                return True
        return False

    def receive_block(self, sender_i, block):
        with self.lock:
            last = self.chain[-1]
            if valid_block(last, block):
                self.chain.append(block)
                save_chain(self.i, self.chain)
            else:
                # чужой блок не ложится на наш tip — возможно, пир ушёл вперёд; reorg при следующем sync
                pass

    def mine_loop(self):
        cf = node_chain_file(self.i)
        while not self.stopped:
            self.adopt_longer_chain()          # сначала догоняем сеть (reorg)
            with self.lock:
                c = list(self.chain)
            blk = chain.mine_block(c, self.addr, max_nonce=500000, out_file=cf)
            if blk:
                with self.lock:
                    self.chain.append(blk)
                    self.mined += 1
                self.broadcast(blk)
            time.sleep(0.05)

def status(nodes):
    lines = []
    for n in nodes:
        c = n.chain
        lines.append("узел %d (порт %d) %-28s высота %4d блоков %4d намайнил %d баланс %.0f %s" % (
            n.i, NODE_PORTS[n.i], n.addr[:28], c[-1]["height"], len(c), n.mined,
            chain.balance_of(c, n.addr), chain.SYMBOL))
    return "\n".join(lines)


def main():
    chain.DIFFICULTY = SIM_DIFFICULTY
    print("Имитируем %d «чужих» узлов на твоём ноуте (localhost, разные папки data\node*)." % PEERS)
    print("Reorg включён: узлы принимают длиннейшую валидную цепь — блоки сходятся в одну.")
    print("Сложность %d -> блок ищется ~раз в секунды (как настоящий2010, без гонки).\n" % SIM_DIFFICULTY)
    addrs = [node_addr(i) for i in range(PEERS)]
    for i, a in enumerate(addrs):
        print("  узел %d -> %s" % (i, a))
    print()

    nodes = []
    for i in range(PEERS):
        n = SimNode(i, [])
        nodes.append(n)
    for n in nodes:
        n.peers = [p for p in nodes if p is not n]

    threads = []
    for n in nodes:
        t = threading.Thread(target=n.mine_loop, daemon=True)
        t.start()
        threads.append(t)

    try:
        for round_i in range(6):
            time.sleep(5)
            print("--- раунд %d ---" % round_i)
            print(status(nodes))
            # синхронизация: сверяем высоты
            heights = [n.chain[-1]["height"] for n in nodes]
            print("высоты: %s | разброс %d (0 = сеть согласована)" % (heights, max(heights) - min(heights)))
    except KeyboardInterrupt:
        pass
    finally:
        for n in nodes:
            n.stopped = True
        for t in threads:
            t.join(timeout=2)
    print("\nФинал:")
    print(status(nodes))


if __name__ == "__main__":
    main()