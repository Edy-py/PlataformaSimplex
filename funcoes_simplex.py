"""Métodos Simplex passo a passo: Primal, Dual e Big M.

Convenções do quadro (tableau):
- a linha 0 é a linha Z, no formato Z - c·x = 0, e a última coluna é o lado direito (RHS);
- as variáveis de decisão são sempre não negativas;
- maximização: ótimo quando não há custo reduzido negativo na linha Z;
- minimização: ótimo quando não há custo reduzido positivo na linha Z.

No Big M, a parte que multiplica M fica em uma linha separada (linha_m), e não somada
a um número grande. Assim o resultado não depende do tamanho dos coeficientes.

As funções solve_* mostram os quadros e devolvem um dicionário com 'status'
('otimo', 'ilimitado', 'infactivel' ou 'interrompido') e, no ótimo, 'z' e 'x'.
"""
import numpy as np
import pandas as pd
import streamlit as st

TOL = 1e-9          # abaixo disto, um valor do quadro é tratado como zero
TOL_FACTIVEL = 1e-7  # folga para decidir se uma variável artificial é zero
ITER_BLAND = 100    # a partir daqui usa a regra de Bland, que impede ciclos
ITER_MAX = 5000


# ==============================
# MONTAGEM DOS QUADROS
# ==============================
def _build_tableau(c, A_ub, b_ub):
    """Monta o quadro para restrições ≤, com uma variável de folga por restrição."""
    c, A_ub, b_ub = (np.array(v, dtype=float) for v in (c, A_ub, b_ub))
    m, n = A_ub.shape
    tableau = np.zeros((m + 1, n + m + 2))
    tableau[0, :n] = -c
    tableau[0, -2] = 1
    tableau[1:, :n] = A_ub
    tableau[1:, n:n + m] = np.eye(m)
    tableau[1:, -1] = b_ub
    base_vars = [f'f{i+1}' for i in range(m)]
    columns = [f'x{i+1}' for i in range(n)] + base_vars + ['Z', 'RHS']
    return tableau, columns, list(base_vars)


def _normalizar_rhs(A, b, tipos):
    """Multiplica por -1 as restrições com lado direito negativo, invertendo a desigualdade."""
    A, b, tipos = np.array(A, dtype=float), np.array(b, dtype=float), list(tipos)
    inverso = {'≤': '≥', '≥': '≤', '=': '='}
    for i in np.where(b < 0)[0]:
        A[i], b[i], tipos[i] = -A[i], -b[i], inverso[tipos[i]]
    return A, b, tipos


def _build_big_m_tableau(c, A, b, tipos, mode='max'):
    """Monta o quadro do Big M para restrições ≤, ≥ e =.

    Devolve o quadro, a linha dos coeficientes de M, os nomes das colunas e a base inicial.
    """
    A, b, tipos = _normalizar_rhs(A, b, tipos)
    m, n = A.shape
    folgas, artificiais, base_vars = [], [], []
    for i, tipo in enumerate(tipos):
        if tipo in ('≤', '≥'):
            folgas.append((i, 1.0 if tipo == '≤' else -1.0))
        if tipo == '≤':
            base_vars.append(f's{len(folgas)}')
        else:
            artificiais.append(i)
            base_vars.append(f'a{len(artificiais)}')

    col_names = ([f'x{i+1}' for i in range(n)] + [f's{i+1}' for i in range(len(folgas))]
                 + [f'a{i+1}' for i in range(len(artificiais))] + ['Z', 'RHS'])
    tableau = np.zeros((m + 1, len(col_names)))
    tableau[0, :n] = -np.array(c, dtype=float)
    tableau[0, -2] = 1
    tableau[1:, :n] = A
    tableau[1:, -1] = b
    for k, (i, sinal) in enumerate(folgas):
        tableau[i + 1, n + k] = sinal

    # Penalidade: +M na linha Z em maximização e -M em minimização. Como as artificiais
    # começam na base, a coluna delas precisa ser zerada em seguida.
    sinal_m = 1.0 if mode == 'max' else -1.0
    linha_m = np.zeros(len(col_names))
    for k, i in enumerate(artificiais):
        coluna = n + len(folgas) + k
        tableau[i + 1, coluna] = 1
        linha_m[coluna] = sinal_m
    for i in artificiais:
        linha_m -= sinal_m * tableau[i + 1]
    return tableau, linha_m, col_names, base_vars


# ==============================
# EXIBIÇÃO
# ==============================
def _formatar(valor, coef_m=0.0):
    """Formata um número do quadro, com a parte em M quando houver (ex.: '-2.00M + 3.00')."""
    if abs(coef_m) <= TOL:
        return f"{valor + 0.0:.2f}"
    if abs(valor) <= TOL:
        return f"{coef_m:.2f}M"
    return f"{coef_m:.2f}M {'+' if valor > 0 else '-'} {abs(valor):.2f}"


def show_tableau_streamlit(tableau, columns, base_vars, title="Quadro", iteration=None,
                           ratios=None, linha_m=None):
    """Exibe o quadro atual, com a coluna da razão quando informada."""
    st.markdown(f"#### {title} {f'({iteration})' if iteration else ''}")
    m_z = linha_m if linha_m is not None else np.zeros(tableau.shape[1])
    linhas = [[_formatar(v, k) for v, k in zip(tableau[0], m_z)]]
    linhas += [[_formatar(v) for v in linha] for linha in tableau[1:]]
    df = pd.DataFrame(linhas, columns=columns)
    df.insert(0, 'Base', ['Z'] + base_vars)
    if ratios is not None:
        df['Razão'] = ['-'] + [f'{r:.2f}' if np.isfinite(r) else '-' for r in ratios]
    st.dataframe(df, width="stretch")


def _show_final_result(z, x, mode):
    """Exibe o valor ótimo e as variáveis de decisão."""
    st.markdown("### 🏁 Solução Final")
    col1, col2 = st.columns(2)
    col1.metric(label="Z ótimo", value=_formatar(z))
    col2.metric(label="Modo", value="Maximização" if mode == 'max' else "Minimização")
    st.markdown("### 📈 Variáveis de Decisão:")
    num_cols = min(max(2, len(x) // 3 + 1), 5)
    cols = st.columns(num_cols)
    for i, valor in enumerate(x):
        cols[i % num_cols].metric(label=f'x{i+1}', value=_formatar(valor))


# ==============================
# NÚCLEO DO ALGORITMO
# ==============================
def _pivot(tableau, pivot_row, pivot_col, linha_m=None):
    """Pivoteamento de Gauss-Jordan: a coluna do pivô vira um vetor unitário."""
    tableau[pivot_row] /= tableau[pivot_row, pivot_col]
    for i in range(tableau.shape[0]):
        if i != pivot_row:
            tableau[i] -= tableau[i, pivot_col] * tableau[pivot_row]
    if linha_m is not None:
        linha_m -= linha_m[pivot_col] * tableau[pivot_row]


def _coluna_que_entra(tableau, linha_m, mode, bland):
    """Índice da variável que melhora Z, ou None se o quadro já é ótimo."""
    sinal = 1.0 if mode == 'max' else -1.0
    z = sinal * tableau[0, :-2]
    if linha_m is not None:
        # M é maior que qualquer número: a parte em M decide, e a outra só desempata.
        m = sinal * linha_m[:-2]
        candidatas = np.where(m < -TOL)[0]
        if len(candidatas):
            return candidatas[0] if bland else candidatas[np.argmin(m[candidatas])]
        z = np.where(m > TOL, 0.0, z)
    candidatas = np.where(z < -TOL)[0]
    if not len(candidatas):
        return None
    return candidatas[0] if bland else candidatas[np.argmin(z[candidatas])]


def _run_simplex_loop(tableau, columns, base_vars, mode, method_name="Simplex", linha_m=None):
    """Repete o Simplex Primal até o ótimo. Devolve 'otimo', 'ilimitado' ou 'interrompido'."""
    titulo = f"Quadro {method_name}"
    for iteration in range(1, ITER_MAX + 1):
        bland = iteration > ITER_BLAND
        pivot_col = _coluna_que_entra(tableau, linha_m, mode, bland)
        if pivot_col is None:
            show_tableau_streamlit(tableau, columns, base_vars, title=f"{titulo} final", linha_m=linha_m)
            return 'otimo'

        col, rhs = tableau[1:, pivot_col], tableau[1:, -1]
        ratios = np.full(len(col), np.inf)
        positivos = col > TOL
        ratios[positivos] = np.maximum(rhs[positivos], 0) / col[positivos]
        show_tableau_streamlit(tableau, columns, base_vars, title=titulo, iteration=iteration,
                               ratios=ratios, linha_m=linha_m)
        if not positivos.any():
            st.error("⚠️ Solução ilimitada.")
            return 'ilimitado'

        empatadas = np.where(ratios <= ratios.min() + TOL)[0]
        if bland:
            linha = min(empatadas, key=lambda i: columns.index(base_vars[i]))
        else:  # no empate, prefere tirar da base uma variável artificial e o maior pivô
            linha = max(empatadas, key=lambda i: (base_vars[i].startswith('a'), col[i]))
        st.markdown(f"**{method_name}:** Sai `{base_vars[linha]}` → Entra `{columns[pivot_col]}`")
        base_vars[linha] = columns[pivot_col]
        _pivot(tableau, linha + 1, pivot_col, linha_m)

    st.error("⚠️ Limite de iterações atingido sem concluir o cálculo.")
    return 'interrompido'


def _concluir(status, tableau, base_vars, mode, n):
    """Mostra a solução, se houver, e monta o dicionário de resposta."""
    if status != 'otimo':
        return {'status': status}
    x = [float(tableau[base_vars.index(f'x{i+1}') + 1, -1]) if f'x{i+1}' in base_vars else 0.0
         for i in range(n)]
    z = float(tableau[0, -1])
    _show_final_result(z, x, mode)
    return {'status': 'otimo', 'z': z, 'x': x}


# ==============================
# MÉTODOS
# ==============================
def solve_simplex_step_by_step(c, A_ub, b_ub, mode='max'):
    """Primal Simplex, para restrições ≤ com lado direito não negativo."""
    if np.any(np.array(b_ub, dtype=float) < 0):
        st.warning("🔄 O Primal Simplex exige lado direito não negativo. Usando o **Método Big M**.")
        return solve_big_m_step_by_step(c, A_ub, b_ub, ['≤'] * len(b_ub), mode)
    tableau, columns, base_vars = _build_tableau(c, A_ub, b_ub)
    status = _run_simplex_loop(tableau, columns, base_vars, mode, method_name="Primal Simplex")
    return _concluir(status, tableau, base_vars, mode, len(c))


def solve_dual_simplex_step_by_step(c, A_ub, b_ub, mode='max'):
    """Dual Simplex, para restrições ≤ quando a linha Z já é ótima e há lado direito negativo."""
    tableau, columns, base_vars = _build_tableau(c, A_ub, b_ub)
    if _coluna_que_entra(tableau, None, mode, False) is not None:
        st.warning("🔄 O Dual Simplex exige a linha Z já ótima. Usando o **Método Big M**.")
        return solve_big_m_step_by_step(c, A_ub, b_ub, ['≤'] * len(b_ub), mode)

    for iteration in range(1, ITER_MAX + 1):
        bland = iteration > ITER_BLAND
        negativas = np.where(tableau[1:, -1] < -TOL)[0]
        if not len(negativas):
            show_tableau_streamlit(tableau, columns, base_vars, title="Dual Quadro final")
            st.success("✅ Solução Dual encontrada!")
            return _concluir('otimo', tableau, base_vars, mode, len(c))

        if bland:
            linha = min(negativas, key=lambda i: columns.index(base_vars[i]))
        else:
            linha = negativas[np.argmin(tableau[negativas + 1, -1])]
        pivos = tableau[linha + 1, :-2]
        show_tableau_streamlit(tableau, columns, base_vars, title="Dual Quadro", iteration=iteration)
        ratios = np.full(len(pivos), np.inf)
        validas = pivos < -TOL
        if not validas.any():
            st.error("❌ Problema infactível.")
            return {'status': 'infactivel'}
        ratios[validas] = np.abs(tableau[0, :-2][validas] / pivos[validas])
        pivot_col = np.where(ratios <= ratios.min() + TOL)[0][0]
        st.markdown(f"**Dual:** Sai `{base_vars[linha]}` → Entra `{columns[pivot_col]}`")
        base_vars[linha] = columns[pivot_col]
        _pivot(tableau, linha + 1, pivot_col)

    st.error("⚠️ Limite de iterações atingido sem concluir o cálculo.")
    return {'status': 'interrompido'}


def solve_big_m_step_by_step(c, A, b, tipos, mode='max'):
    """Big M, para qualquer combinação de restrições ≤, ≥ e =."""
    st.info("⚙️ Inicializando **Método Big M** (M representa um número maior que qualquer outro).")
    if np.any(np.array(b, dtype=float) < 0):
        st.caption("Restrições com lado direito negativo foram multiplicadas por -1.")
    tableau, linha_m, columns, base_vars = _build_big_m_tableau(c, A, b, tipos, mode)
    status = _run_simplex_loop(tableau, columns, base_vars, mode, method_name="Big M", linha_m=linha_m)
    if status == 'interrompido':
        return {'status': status}

    escala = max(1.0, float(np.max(np.abs(np.array(b, dtype=float)))))
    restantes = [tableau[i + 1, -1] for i, v in enumerate(base_vars) if v.startswith('a')]
    if any(v > TOL_FACTIVEL * escala for v in restantes):
        st.error("❌ **Solução Infactível:** variáveis artificiais permanecem positivas. "
                 "Nenhum ponto atende a todas as restrições.")
        return {'status': 'infactivel'}
    if status == 'otimo':
        st.success("✅ Solução ótima encontrada (variáveis artificiais zeradas).")
    return _concluir(status, tableau, base_vars, mode, len(c))


def solve_automatico(c, A, b, tipos, mode='max'):
    """Escolhe o método: Primal ou Dual quando se aplicam, e Big M nos demais casos."""
    if "=" in tipos:
        st.warning("⚠️ Igualdades detectadas: Usando **Método Big M**.")
        return solve_big_m_step_by_step(c, A, b, tipos, mode)

    # Converte ≥ em ≤ multiplicando a restrição por -1
    sinais = np.array([-1.0 if t == "≥" else 1.0 for t in tipos])
    A_norm = np.array(A, dtype=float) * sinais[:, None]
    b_norm = np.array(b, dtype=float) * sinais
    z_row = -np.array(c, dtype=float)
    z_otimo = np.all(z_row >= 0) if mode == 'max' else np.all(z_row <= 0)

    if np.all(b_norm >= 0):
        st.success("✅ Problema Padrão. Usando **Primal Simplex**.")
        return solve_simplex_step_by_step(c, A_norm, b_norm, mode)
    if z_otimo:
        st.success("✅ RHS Negativo e Z Ótimo. Usando **Dual Simplex**.")
        return solve_dual_simplex_step_by_step(c, A_norm, b_norm, mode)
    st.warning("🔄 Problema Misto. Usando **Método Big M**.")
    return solve_big_m_step_by_step(c, A, b, tipos, mode)
