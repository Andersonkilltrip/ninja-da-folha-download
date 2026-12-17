import unittest
from retencao import antigas


def release(numero):
    v = f"0.1.{numero}"
    nomes = ["atualizacao.json", f"NinjaDaFolha-{v}.pck", f"NinjaDaFolha-Setup-{v}.exe"]
    return dict(id=numero, tag_name="v"+v, published_at=numero, draft=False, prerelease=False,
                assets=[dict(name=n, size=12, state="uploaded", digest="sha256:"+"a"*64) for n in nomes])


class Regras(unittest.TestCase):
    def test_retencao(self):
        itens = [release(i) for i in range(34, 40)]
        itens[-1]["draft"] = True
        itens[-2]["prerelease"] = True
        self.assertEqual(antigas(itens, itens[3]), [itens[0]])
        self.assertFalse(antigas(itens[1:], itens[3]))

    def test_recuperacao_e_incompleta(self):
        itens = [release(i) for i in range(4)]
        with self.assertRaises(RuntimeError):
            antigas(itens, itens[2])
        itens[2]["assets"].pop()
        with self.assertRaises(RuntimeError):
            antigas(itens, itens[-1])
