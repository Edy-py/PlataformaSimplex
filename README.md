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
2. Se todas as restrições forem `≤` com lado direito não negativo, usa Primal Simplex.
3. Se, após converter `≥` em `≤`, houver lado direito negativo e a linha de Z atender ao critério de otimalidade do código, usa Dual Simplex.
4. Nos demais casos, usa Big M.

Nos modos manuais, todas as restrições são tratadas como `≤`.

## Tecnologias

Python, Streamlit, NumPy, pandas

## Como executar

```bash
git clone https://github.com/Edy-py/PlataformaSimplex.git
cd PlataformaSimplex
pip install streamlit numpy pandas
streamlit run plataformaSimplex.py
```

## Estrutura

| Arquivo ou pasta | Conteúdo |
|---|---|
| `plataformaSimplex.py` | Interface e entrada dos dados |
| `funcoes_simplex.py` | Montagem dos quadros, pivoteamento e métodos |
| `.devcontainer/` | Ambiente de desenvolvimento em contêiner |

## Limitações

- O método Big M tem um erro conhecido em minimização: problemas viáveis com restrições `≥` ou `=` costumam ser informados como infactíveis. Em maximização, o erro ocorre em alguns casos. Confira esses resultados por outro meio.
- No Big M, restrições com lado direito negativo não são normalizadas e podem gerar resultado incorreto.

Problemas podem ser relatados nas [Issues](https://github.com/Edy-py/PlataformaSimplex/issues).

## Autor

**Edílson Alves da Silva**, Ciência da Computação, Universidade Federal de Catalão (UFCAT).

Parte significativa da interface foi desenvolvida com auxílio de ferramentas de Inteligência Artificial, com revisão, ajuste e integração da lógica matemática feitos pelo autor.
