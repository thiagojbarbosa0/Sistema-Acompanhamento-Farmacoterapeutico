# Proveniência e limitações dos diagramas

Os dois arquivos `diagramas/EER_FINAL.drawio.xml` e `diagramas/RELACIONAL_FINAL.drawio.xml` **não estavam presentes no ZIP original recebido em 18/11/2026**, apesar de citados no README, no manifesto e nos relatórios.

Para não entregar um pacote incompleto, esta revisão gerou **diagramas substitutos editáveis** baseados nas fontes efetivamente disponíveis:
- Relatórios `ETAPA_1_MODELO_EER_FINAL.pdf` e `ETAPA_2_MAPEAMENTO_RELACIONAL_FINAL.pdf`.
- Modelo operacional `backend/app/schema.py`, com 20 tabelas e 28 restrições FK (30 colunas de FK na revisão atual).
- Slides `apresentacao/Acompanhamento_Farmacoterapeutico_Grupo3_APRESENTACAO.pdf`.

**O EER reconstruído não é uma reprodução fiel do layout, do desenho completo de atributos nem da distribuição de cardinalidades dos XMLs originais.** Mostra as 13 entidades fortes centrais, entidade fraca, especialização, associativas e relacionamentos nomeados para apoiar a apresentação. Os nomes e posições de alguns relacionamentos de apoio foram inferidos a partir das FKs do banco. É necessário verificar a conformidade com o minimundo e o desenho original do grupo antes de declarar a entrega conceitual final.

O diagrama relacional foi reconstruído diretamente do esquema SQLAlchemy, preservando as 20 relações, colunas, PKs e cada ligação de FK. O validador `scripts/validar_entrega.py` verifica correspondência semântica, mas não substitui revisão conceitual visual.

Na revisão atual, o EER liga consulta e atendimento separadamente ao paciente. O relacional reproduz as 28 restrições de FK do esquema atual. Os quatro relatórios PDF e a apresentação registram a entrega original.
