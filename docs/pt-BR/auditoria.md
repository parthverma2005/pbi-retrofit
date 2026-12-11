# audit (auditoria)

`pbi-retrofit audit RELATORIO` lê um relatório (PBIP, formato PBIR) e lista o que está quebrado ou
provavelmente errado. Não altera nada e não precisa de modelo nem de arquivo de layout. Como todo
comando, funciona só na sua máquina.

```bash
pbi-retrofit --lang pt audit ./MeuRelatorio
pbi-retrofit audit ./MeuRelatorio --json      # um objeto por achado: level, code, page, visual, detail
pbi-retrofit --lang pt audit ./MeuRelatorio -o auditoria.txt
```

O código de saída é 1 quando há pelo menos um problema, então dá para usar num pipeline.

## Problemas: algo está quebrado

| Código | Significado |
| --- | --- |
| `ref` | Campo que não está no modelo semântico, botão que leva a página ou bookmark que não existe, imagem que falta no `report.json`, grupo que não existe, medida com o mesmo nome de uma coluna da sua tabela ou de outra medida (o Power BI Desktop não abre o modelo) |

## Avisos: provavelmente não é o que o autor queria

| Código | Significado |
| --- | --- |
| `textbox` | O texto de uma caixa provavelmente não cabe na altura: o Power BI pode mostrar barra de rolagem. Só aparecem caixas claramente baixas (o tamanho é estimado pelos metadados) |
| `card_label` | Card de um valor mostra o título do visual e também o próprio rótulo: o nome aparece duas vezes |
| `outside` | Visual visível passa da borda da página: fica cortado, ou a página estica ao exportar |
| `hidden_filter` | Slicer oculto (ou num grupo oculto) com seleção salva: filtra a página e quem lê não vê |
| `orphan` | Bookmark aponta para página ou visuais que não existem mais |

## Observações: bom saber antes de mexer

| Código | Significado |
| --- | --- |
| `no_alt_text` | {count} gráficos, tabelas, matrizes ou cards visíveis não têm texto alternativo: pessoas que usam leitores de tela podem não entender sua finalidade |
| `covered` | Visual de dados totalmente coberto por outro: quem lê nunca o vê |
| `composed` | Página desenhada à mão (muitos cards, visuais sobrepostos, botões que abrem bookmarks): numa migração, o corpo deve ser mantido (`body: keep`) |
| `theme` | Visuais tiram parte do conteúdo do tema (por exemplo, rótulos "valor (percentual)"): uma troca de tema os mudaria. O `migrate` os preserva |
| `nofields` | O modelo semântico não está junto do relatório, então os campos não foram checados |
