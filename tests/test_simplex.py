"""Compara os métodos com o SciPy em problemas aleatórios e confere a tela."""
import logging
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from scipy.optimize import linprog
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
logging.disable(logging.WARNING)
import funcoes_simplex as fs  # noqa: E402

SEMENTE, QUANTIDADE = 2026, 1500


def referencia(c, A, b, tipos, modo):
    """Resolve com o SciPy. Status: 'otimo', 'infactivel' ou 'ilimitado'."""
    s = 1 if modo == 'min' else -1
    A, b, c = np.array(A, float), np.array(b, float), np.array(c, float)
    ub = [i for i, t in enumerate(tipos) if t != '=']
    eq = [i for i, t in enumerate(tipos) if t == '=']
    sinal = np.array([1 if tipos[i] == '≤' else -1 for i in ub])
    dados = dict(A_ub=A[ub] * sinal[:, None] if ub else None, b_ub=b[ub] * sinal if ub else None,
                 A_eq=A[eq] if eq else None, b_eq=b[eq] if eq else None, method='highs')
    if linprog(np.zeros(len(c)), **dados).status == 2:
        return 'infactivel', None
    r = linprog(s * c, **dados)
    return ('otimo', s * r.fun) if r.status == 0 else ('ilimitado', None)


class TestContraSciPy(unittest.TestCase):
    def setUp(self):
        falso = mock.MagicMock()
        falso.columns.side_effect = lambda n: [mock.MagicMock() for _ in range(n if isinstance(n, int) else len(n))]
        p = mock.patch.object(fs, 'st', falso)
        p.start()
        self.addCleanup(p.stop)

    def conferir(self, resolver, c, A, b, tipos, modo):
        status, z = referencia(c, A, b, tipos, modo)
        r = resolver()
        problema = dict(c=c, A=A, b=b, tipos=tipos, modo=modo, resposta=r, esperado=(status, z))
        self.assertEqual(r['status'], status, problema)
        if status == 'otimo':
            tol = 1e-6 * max(1, abs(z))
            self.assertAlmostEqual(r['z'], z, delta=tol, msg=problema)
            x, lado = np.array(r['x']), np.array(A, float) @ np.array(r['x'])
            self.assertAlmostEqual(float(np.dot(c, x)), z, delta=tol, msg=problema)
            self.assertTrue(np.all(x >= -1e-6), problema)
            for v, t, alvo in zip(lado, tipos, b):
                folga = 1e-6 * max(1, abs(alvo))
                self.assertTrue({'≤': v <= alvo + folga, '≥': v >= alvo - folga,
                                 '=': abs(v - alvo) <= folga}[t], problema)

    def sortear(self, rng, tipos_possiveis):
        n, m = int(rng.integers(1, 6)), int(rng.integers(1, 6))
        escala = int(rng.choice([1, 1, 1, 500]))
        minimo = int(rng.choice([0, -9]))
        return ((rng.integers(-9, 10, n) * escala).tolist(), rng.integers(minimo, 10, (m, n)).tolist(),
                (rng.integers(-15, 30, m) * escala).tolist(),
                [str(t) for t in rng.choice(tipos_possiveis, m)], str(rng.choice(['max', 'min'])))

    def test_automatico(self):
        rng = np.random.default_rng(SEMENTE)
        for _ in range(QUANTIDADE):
            p = self.sortear(rng, ['≤', '≥', '='])
            self.conferir(lambda: fs.solve_automatico(*p), *p)

    def test_big_m_direto(self):
        rng = np.random.default_rng(SEMENTE + 1)
        for _ in range(QUANTIDADE):
            p = self.sortear(rng, ['≤', '≥', '='])
            self.conferir(lambda: fs.solve_big_m_step_by_step(*p), *p)

    def test_primal_e_dual_manuais(self):
        rng = np.random.default_rng(SEMENTE + 2)
        for _ in range(QUANTIDADE):
            c, A, b, tipos, modo = self.sortear(rng, ['≤'])
            for metodo in (fs.solve_simplex_step_by_step, fs.solve_dual_simplex_step_by_step):
                self.conferir(lambda: metodo(c, A, b, modo), c, A, b, tipos, modo)

    def test_caso_que_dava_infactivel(self):
        r = fs.solve_big_m_step_by_step([2, 3], [[1, 1], [1, 3]], [4, 6], ['≥', '≥'], 'min')
        self.assertEqual(r['status'], 'otimo')
        self.assertAlmostEqual(r['z'], 9)

    def test_exemplo_de_beale_nao_entra_em_ciclo(self):
        c = [0.75, -150, 0.02, -6]
        A = [[0.25, -60, -0.04, 9], [0.5, -90, -0.02, 3], [0, 0, 1, 0]]
        p = (c, A, [0, 0, 1], ['≤'] * 3, 'max')
        self.conferir(lambda: fs.solve_automatico(*p), *p)

    def test_numeros_grandes_nao_viram_m(self):
        self.assertEqual(fs._formatar(1500), '1500.00')
        self.assertEqual(fs._formatar(3, -2), '-2.00M + 3.00')


class TestTela(unittest.TestCase):
    def test_minimizacao_com_igualdade(self):
        at = AppTest.from_file(str(RAIZ / 'plataformaSimplex.py'), default_timeout=60).run()
        at.sidebar.radio[0].set_value('min').run()
        for chave, valor in {'c0': 2.0, 'c1': 3.0, 'a11': 3.0, 'b0': 4.0, 'b1': 6.0}.items():
            at.number_input(key=chave).set_value(valor)
        at.selectbox(key='tipo0').set_value('=')
        at.selectbox(key='tipo1').set_value('≥')
        at.button[0].click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)
        self.assertEqual({m.label: m.value for m in at.metric}['Z ótimo'], '9.00')


if __name__ == '__main__':
    unittest.main()
