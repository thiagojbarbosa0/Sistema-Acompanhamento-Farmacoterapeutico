# Execução e demonstração — Fedora

## 1. Terminal — entrar no projeto

```bash
cd "/home/thiago_jj/BD/Projeto Final/Grupo3_Farmacoterapia_Completo"
```

## 2. Antes do dia — apenas preparar

```bash
bash scripts/SUPER_MEGA_FEDORA.sh preparar
```

O comando cria `.env` local se necessário, verifica arquivos e testes e pré-constrói/pré-baixa imagens. Requer internet para imagens/pacotes na primeira execução, mas não inicia contêineres.

## 3. No dia — iniciar e validar

```bash
bash scripts/SUPER_MEGA_FEDORA.sh apresentar
```

Este modo sobe os serviços e executa seed fictício (somente se não houver pacientes), verificação PostgreSQL, oito consultas SQL e grava evidências.

## 4. Consulta SQL ao vivo

```bash
bash scripts/CONSULTAS_TERMINAL_FEDORA.sh
```

O script faz apenas leituras do banco (além de criar um arquivo de saída local). Para `psql` interativo:

```bash
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Dentro do `psql`:

```sql
\dt
\d paciente
\d medicao_clinica
SELECT cpf, nome_completo FROM paciente;
\q
```

## 5. Diagnóstico

```bash
bash scripts/SUPER_MEGA_FEDORA.sh diagnosticar
docker compose logs --no-color --tail=150 backend
```

`/health` é JSON, não página web. A porta é `APP_PORT` do `.env` (8080 por padrão). Testes Python/SQLite não substituem `app.check_postgres`.

## 6. Encerrar preservando dados

```bash
docker compose down
```

Não utilizar `down -v` em operação normal. Nunca enviar `.env`, `.venv` e outros segredos.

## Windows com PowerShell e Docker Desktop

Abra o Docker Desktop em modo de contêineres Linux. Na raiz do checkout, verifique o Compose
e escolha uma porta livre e um nome de projeto que ainda não esteja em uso. O navegador
acessa somente o Nginx, publicado em loopback.

```powershell
docker compose version
docker info --format '{{.OSType}}'
$porta = 18081
$projeto = 'farmaco-demo-win'
if (Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue) {
    throw "Porta $porta em uso. Escolha outra."
}
$projetosJson = docker compose ls --all --format json
if ($LASTEXITCODE) { throw 'Não foi possível consultar o Docker Compose.' }
$projetos = $projetosJson | ConvertFrom-Json
if ($projetos.Name -contains $projeto) { throw 'Escolha outro nome de projeto.' }
if (docker volume ls --format '{{.Name}}' | Where-Object { $_ -eq "${projeto}_pgdata" }) {
    throw 'Escolha outro nome para evitar reutilizar um volume existente.'
}
foreach ($nome in 'APP_PORT','POSTGRES_DB','POSTGRES_USER','POSTGRES_PASSWORD') {
    if (Test-Path "Env:$nome") { throw "Abra um terminal sem a variável $nome." }
}
$arquivo = Join-Path $env:TEMP "$projeto-$([guid]::NewGuid().ToString('N')).env"
[IO.File]::WriteAllLines($arquivo, @(
    "APP_PORT=$porta"
    'POSTGRES_DB=farmaco_demo'
    'POSTGRES_USER=farmaco_demo'
    "POSTGRES_PASSWORD=$([guid]::NewGuid().ToString('N'))"
), [Text.UTF8Encoding]::new($false))
$compose = @('-p', $projeto, '--env-file', $arquivo)
docker compose @compose up --build -d --wait --wait-timeout 120
if ($LASTEXITCODE) { throw 'Falha ao iniciar. Consulte docker compose @compose logs.' }

$prova = docker compose @compose exec -T db psql -X -U farmaco_demo -d farmaco_demo -Atc "SELECT current_database(), (SELECT count(*) FROM paciente);"
if ($LASTEXITCODE -or $prova -ne 'farmaco_demo|0') { throw 'Banco fictício vazio não confirmado.' }
docker compose @compose exec -T backend python -m app.seed_demo
if ($LASTEXITCODE) { throw 'Falha na carga fictícia.' }
Invoke-RestMethod "http://localhost:$porta/health"
Start-Process "http://localhost:$porta"
```

Em **Painel geral → Prontuário do paciente**, selecione Marina e clique em **Consultar**
para ver data, profissional, estabelecimento e especialidade. O prontuário de Rafael,
no seed, começa sem consultas. O menu **Consultas** permite cadastrar uma diretamente
para ele. Volte ao prontuário e confira a nova linha após recarregar.

Na mesma sessão do PowerShell, verifique o PostgreSQL e execute as oito consultas SQL.

```powershell
$OutputEncoding = [Text.UTF8Encoding]::new($false)
docker compose @compose exec -T backend python -m app.check_postgres
Get-Content -Raw -Encoding utf8 backend/tests/postgres_migration.py | docker compose @compose exec -T backend python -
Get-Content -Raw -Encoding utf8 backend/sql/03_consultas_academicas.sql | docker compose @compose exec -T db psql -X -v ON_ERROR_STOP=1 -U farmaco_demo -d farmaco_demo
# Encerrar a demonstração, preservando o volume.
docker compose @compose down
```
