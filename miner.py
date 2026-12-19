import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain
import wallet


def main():
    addr = wallet.get_or_create_address()
    print("Соло-майнинг %s на адрес: %s" % (chain.SYMBOL, addr))
    print("Сложность %d -> блоки находятся на CPU за секунды. Ты и есть вся сеть." % chain.DIFFICULTY)
    print("Остановить: Ctrl+C\n")

    chain.init_chain()
    blocks =0
    t0 = time.time()
    try:
        while True:
            c = chain.load_chain()
            block = chain.mine_block(c, addr, max_nonce=200000)
            if block is None:
                # при difficulty=1 почти всегда найдётся; на всякий случай поднимаем nonce
                block = chain.mine_block(c, addr, max_nonce=2000000)
            if block:
                blocks += 1
                elapsed = time.time() - t0
                print("Блок #%d | hash %s | награда %.8f %s | %.1f блоков/мин" % (
                    block["height"], block["hash"][:16] + "...", block["reward"], chain.SYMBOL,
                    blocks / (elapsed / 60.0) if elapsed else 0))
            if blocks >=5 and blocks % 5 == 0:
                bal = chain.balance_of(chain.load_chain(), addr)
                print("   -> баланс: %.8f %s" % (bal, chain.SYMBOL))
    except KeyboardInterrupt:
        bal = chain.balance_of(chain.load_chain(), addr)
        print("\nОстановлено. Итог: %d блоков, баланс %.8f %s" % (blocks, bal, chain.SYMBOL))


if __name__ == "__main__":
    main()