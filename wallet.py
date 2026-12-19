import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain

DATA_DIR = chain.DATA_DIR
ADDR_FILE = os.path.join(DATA_DIR, "address.txt")


def new_address():
    """Адрес = sha256('mycoin'+random). Как и в 2010: не криптокошелёк с ключами,
    а строка-получатель для coinbase. Для эксперимента достаточно."""
    import hashlib
    import random
    rnd = "%d" % random.SystemRandom().randint(0, 2**63)
    addr = "MYC_" + hashlib.sha256(("mycoin" + rnd).encode()).hexdigest()[:26]
    return addr


def get_or_create_address():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(ADDR_FILE):
        with open(ADDR_FILE, "r", encoding="utf-8") as f:
            a = f.read().strip()
        if a:
            return a
    a = new_address()
    with open(ADDR_FILE, "w", encoding="utf-8") as f:
        f.write(a)
    return a


def balance(address):
    c = chain.load_chain() or chain.init_chain()
    return chain.balance_of(c, address)


if __name__ == "__main__":
    a = get_or_create_address()
    print("Адрес для получения %s:" % chain.SYMBOL)
    print(a)
    print("Баланс: %.8f %s" % (balance(a), chain.SYMBOL))