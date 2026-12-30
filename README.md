# Plataforma Simplex

Aplicação web que resolve problemas de Programação Linear e mostra cada quadro do método Simplex. Destina-se a estudantes que querem acompanhar o cálculo, e não apenas ver o resultado.

**Acesso:** [abrir a Plataforma Simplex](https://plataformasimplex-b6tyannbyswusrqgypdul3.streamlit.app/)

## O que faz

- Maximiza ou minimiza funções com até 20 variáveis e 20 restrições.
- Resolve por Primal Simplex, Dual Simplex ou Big M.
- No modo automático, aceita restrições `≤`, `≥` e `=` e escolhe o método.
- Exibe os quadros das iterações e a variável que entra e a que sai da base.
- Mostra o valor de Z e das variáveis de decisão.
- Avisa quando identifica solução ilimitada ou infactível.

## Como funciona

No modo automático, a escolha segue estas regras:

1. Se houver igualdade, usa Big M.
2. Converte `≥` em `≤`. Se nenhum lado direito ficar negativo, usa Primal Simplex.
3. Se algum lado direito ficar negativo e a linha Z já for ótima, usa Dual Simplex.
4. Nos demais casos, usa Big M.

Nos modos manuais, todas as restrições são tratadas como `≤`. Se o problema não atender à exigência do método escolhido, a aplicação avisa e usa Big M.

No Big M, a parte multiplicada por M é calculada em separado, sem usar um número grande no lugar dela. Isso evita erros de arredondamento.

## Tecnologias

Python, Streamlit, NumPy, pandas

## Como executar

```bash
git clone https://github.com/Edy-py/PlataformaSimplex.git
cd PlataformaSimplex
pip install -r requirements.txt
streamlit run plataformaSimplex.py
```

## Estrutura

| Arquivo ou pasta | Conteúdo |
|---|---|
| `plataformaSimplex.py` | Interface e entrada dos dados |
| `funcoes_simplex.py` | Montagem dos quadros, pivoteamento e métodos |
| `tests/` | Comparação com o SciPy e teste da tela |
| `.devcontainer/` | Ambiente de desenvolvimento em contêiner |

## Testes

Os resultados são comparados com os do SciPy em 6.000 resoluções de problemas aleatórios: com solução ótima, infactíveis e ilimitados.

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests -v
```

## Limitações

- As variáveis de decisão são sempre maiores ou iguais a zero.
- O cálculo usa ponto flutuante e exibe duas casas decimais.

Problemas podem ser relatados nas [Issues](https://github.com/Edy-py/PlataformaSimplex/issues).

## Autor

**Edílson Alves da Silva**, Ciência da Computação, Universidade Federal de Catalão (UFCAT).

Parte significativa da interface foi desenvolvida com auxílio de ferramentas de Inteligência Artificial, com revisão, ajuste e integração da lógica matemática feitos pelo autor.
