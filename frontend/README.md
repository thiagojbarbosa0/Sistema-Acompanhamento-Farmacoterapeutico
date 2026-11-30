# Frontend — Etapa 4

Interface acadêmica em **HTML, CSS e JavaScript**, servida por Nginx. Ela não acessa o banco diretamente: utiliza as rotas `/api/*` do backend via proxy reverso.

Funcionalidades: painel com estatísticas, cadastro/lista/edição/exclusão das 20 relações, formulários dinâmicos a partir de `/api/meta`, seleção de FKs inclusive CPF (texto), prontuário por paciente com totais e histórico paginado de consultas (data e hora, profissional, estabelecimento e especialidade), consultas agregadas, paginação e filtros.

Arquivos: `index.html`, `styles.css`, `app.js`. Para usar, inicie o Docker Compose na raiz e acesse `http://localhost:8080` (ou a porta configurada).

Observação: a interface é demonstrativa e não foi projetada para dados pessoais reais; não há login ou controle de acesso.
