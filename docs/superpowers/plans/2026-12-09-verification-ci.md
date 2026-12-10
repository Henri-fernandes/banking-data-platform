# Verificação compartilhada e CI — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Método preservado: execução sequencial nesta sessão, com revisão humana; sem subagentes.

**Goal:** Executar a mesma verificação de ambiente e testes localmente e em um job gratuito do GitHub Actions, recusando sucesso sem testes executados.

**Architecture:** scripts/verify.py reutiliza bootstrap.run(root, "check") e unittest da biblioteca padrão. O workflow apenas seleciona CPython a partir do pyproject.toml, cria uma .venv efêmera e chama esse verificador. Testes do verificador executam suítes artificiais em checkouts temporários, sem descobrir recursivamente a suíte real.

**Tech Stack:** CPython 3.12.10, biblioteca padrão, PowerShell, GitHub Actions em windows-2025 x64.

**Spec:** [FND-003](../../../specs/0003-verification-ci.md). Data: 09/12/2026. Base: f4c72dc; branch de execução feat/verification-ci preservada. Estado: integrada na main por a457005; CI do PR e da main aprovados; encerramento documental local ainda sem commit.

## Global Constraints

- Versão exigida no pyproject.toml: `==3.12.10`; não duplicar essa seleção no workflow.
- Um job em runner padrão GitHub-hosted windows-2025, arquitetura x64; executar somente se o repositório for público.
- Timeout de dez minutos; cancelar execução anterior do mesmo PR/ref quando substituída.
- contents: read; demais permissões não concedidas; persist-credentials false.
- Sem download de bases, cache de pacotes ou upload de artefatos.
- Biblioteca padrão, sem novas dependências locais; criação temporária sem pip e preservação da .venv do autor.
- Seguir as [condições operacionais](../../../AGENTS.md#condições-operacionais), incluindo autorização específica para cada commit, envio, PR e merge. As etapas abaixo não autorizam esses atos.
- Escopo e plano aprovados em 09/12/2026, incluindo o provisionamento efêmero de CPython pelo setup-python no runner gratuito, sem instalação local adicional. Execução remota depende da publicação autorizada.

## Review Focus

1. Checkout com espaços e execução fora da raiz: encontrar a suíte pelo caminho do script; teste da tarefa 1.
2. Python de outro ambiente, mesmo na versão certa: recusar antes de importar testes; teste da tarefa 1.
3. Diretório tests ausente ou descoberta vazia: retornar falha; teste da tarefa 1.
4. Skip em setUpClass, que não incrementa testsRun: recusar quando toda a suíte for ignorada e aceitar se outro teste passar; teste da tarefa 1.
5. Exceção em load_tests ou importação: retornar falha de descoberta sem anunciar suíte aprovada; teste da tarefa 1.

## Arquivos e interfaces

| Arquivo | Ação e responsabilidade |
|---|---|
| scripts/verify.py | Criar CLI; importar bootstrap a partir do diretório scripts |
| tests/test_verify.py | Criar testes de subprocesso com suítes temporárias |
| .github/workflows/verify.yml | Criar um job chamando scripts/verify.py |
| README.md e docs/development.md | Atualizar comandos e limites após execução local |
| AGENTS.md | Manter ponteiro para a FND-003; indicar comando comprovado após implementação |
| specs/0003-verification-ci.md e este plano | Registrar autorização, resultados, skips, escopo e pendências |

scripts/bootstrap.py, tests/test_bootstrap.py, pyproject.toml e .gitignore permanecem na versão integrada. A interface existente bootstrap.run(root: Path, mode: str) -> int já satisfaz o reaproveitamento; não há necessidade identificada de refatorar o bootstrap.

## Task 1: verificador com testes de comportamento

**Files:** Create scripts/verify.py e tests/test_verify.py. Read scripts/bootstrap.py, tests/test_bootstrap.py e pyproject.toml. Critérios: AC-01 a AC-06.

**Interfaces:** Consome bootstrap.run(root: Path, mode: str) -> int, em modo check. Produz verify.run(root: Path) -> int e verify.main(argv: list[str] | None = None) -> int; CLI sem argumentos posicionais, códigos 0/1/2.

- [x] **Step 1: registrar o ambiente e escrever o teste antes do verificador.**

Executar os comandos existentes abaixo e registrar saídas/skips. Registrar inventário e SHA-256 dos pares ordenados caminho relativo/hash dos arquivos da .venv e hashes dos arquivos de código/configuração existentes, usando a biblioteca padrão, para comparar após a tarefa. Não incluir timestamps como prova de conteúdo.

```powershell
.\.venv\Scripts\python.exe -B scripts/bootstrap.py check
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
git status --short --branch
```

Criar tests/test_verify.py com o conteúdo abaixo. A asserção de presença do verificador deve produzir RED explícito antes de copiar arquivos ou preparar o ambiente temporário. As fixtures copiam somente scripts e configuração, nunca a .venv do autor.

```python
from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "scripts" / "verify.py"
PASS = "import unittest\nclass Sample(unittest.TestCase):\n def test_ok(self): self.assertEqual(2 + 2, 4)\n"


def snapshot(root: Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*") if p.is_file()
    }


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(VERIFY.is_file(), "Verifier implementation is missing")
        self.temp = tempfile.TemporaryDirectory(prefix="bdp verify ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "checkout with spaces"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "tests").mkdir()
        for name in ("bootstrap.py", "verify.py"):
            shutil.copyfile(ROOT / "scripts" / name, self.root / "scripts" / name)
        shutil.copyfile(ROOT / "pyproject.toml", self.root / "pyproject.toml")
        self.write(PASS)

    def write(self, source, name="test_sample.py"):
        (self.root / "tests" / name).write_text(source, encoding="utf-8")

    def environment(self):
        target = self.root / ".venv"
        if not target.exists():
            venv.EnvBuilder(with_pip=False).create(target)
        return target / ("Scripts/python.exe" if sys.platform == "win32"
                         else "bin/python")

    def cli(self, *args, executable=None, cwd=None):
        python = executable if executable is not None else self.environment()
        return subprocess.run(
            [str(python), "-B", str(self.root / "scripts" / "verify.py"), *args],
            cwd=cwd, capture_output=True, text=True, timeout=60,
        )

    def guard_suite(self):
        self.write(
            "from pathlib import Path\n"
            "Path(__file__).with_name('suite_imported').write_text('unexpected')\n"
            + PASS
        )

    def assert_not_imported(self):
        self.assertFalse((self.root / "tests" / "suite_imported").exists())

    def test_pass_outside_root_and_preserve_checkout(self):
        self.environment()
        before = snapshot(self.root)
        result = self.cli(cwd=self.root.parent)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("discovered=1 executed=1 skipped=0", result.stdout)
        self.assertEqual(snapshot(self.root), before)

    def test_failure_and_runtime_error(self):
        for body in ("self.fail('controlled failure')", "raise RuntimeError('controlled error')"):
            with self.subTest(body=body):
                self.write("import unittest\nclass Sample(unittest.TestCase):\n def test_bad(self): " + body + "\n")
                result = self.cli()
                self.assertEqual(result.returncode, 1)
                self.assertIn("executed=1", result.stdout)

    def test_discovery_errors(self):
        for source in ("raise ImportError('controlled import')\n",
                       "def load_tests(loader, tests, pattern):\n raise RuntimeError('controlled hook')\n"):
            with self.subTest(source=source):
                self.write(source)
                result = self.cli()
                self.assertEqual(result.returncode, 1)
                self.assertIn("discovery failed", result.stderr)

    def test_empty_and_missing_test_directory(self):
        (self.root / "tests" / "test_sample.py").unlink()
        self.assertEqual(self.cli().returncode, 1)
        (self.root / "tests").rmdir()
        self.assertEqual(self.cli().returncode, 1)

    def test_all_skipped_and_class_skip(self):
        for source in (
            "import unittest\nclass Sample(unittest.TestCase):\n @unittest.skip('controlled')\n def test_skip(self): pass\n",
            "import unittest\nclass Sample(unittest.TestCase):\n @classmethod\n def setUpClass(cls): raise unittest.SkipTest('controlled class')\n def test_skip(self): pass\n",
        ):
            with self.subTest(source=source):
                self.write(source)
                result = self.cli()
                self.assertEqual(result.returncode, 1)
                self.assertIn("no tests executed without skip", result.stderr)

    def test_partial_skip_is_visible(self):
        self.write(PASS)
        cases = (
            ("import unittest\n@unittest.skip('controlled partial skip')\nclass Skipped(unittest.TestCase):\n def test_skip(self): pass\n", 2),
            ("import unittest\nclass Skipped(unittest.TestCase):\n @classmethod\n def setUpClass(cls): raise unittest.SkipTest('controlled partial skip')\n def test_skip(self): pass\n", 1),
        )
        for source, executed in cases:
            with self.subTest(executed=executed):
                self.write(source, "test_skip.py")
                result = self.cli()
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f"discovered=2 executed={executed} skipped=1", result.stdout)
                self.assertIn("controlled partial skip", result.stderr)

    def test_missing_environment_and_wrong_caller(self):
        self.guard_suite()
        self.assertEqual(self.cli(executable=sys.executable).returncode, 1)
        self.assertFalse((self.root / ".venv").exists())
        self.assert_not_imported()
        self.environment()
        self.assertEqual(self.cli(executable=sys.executable).returncode, 1)
        self.assert_not_imported()

    def test_invalid_environment_and_config_preserved(self):
        executable = self.environment()
        self.guard_suite()
        cfg = self.root / ".venv" / "pyvenv.cfg"
        valid = cfg.read_text(encoding="utf-8")
        cfg.write_text(valid.replace("include-system-site-packages = false",
                                     "include-system-site-packages = true"), encoding="utf-8")
        before = snapshot(self.root)
        self.assertEqual(self.cli(executable=executable).returncode, 1)
        self.assert_not_imported()
        self.assertEqual(snapshot(self.root), before)
        cfg.write_text(valid, encoding="utf-8")
        config = self.root / "pyproject.toml"
        config.write_text('[project]\nrequires-python = "==0.0.0"\n', encoding="utf-8")
        before = snapshot(self.root)
        self.assertEqual(self.cli(executable=executable).returncode, 1)
        self.assert_not_imported()
        self.assertEqual(snapshot(self.root), before)

    def test_invalid_usage(self):
        result = self.cli("unexpected")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: executar RED e registrar a causa.**

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_verify.py -v
```

Esperado antes de criar scripts/verify.py: nove testes com falha explícita Verifier implementation is missing. Erro de sintaxe ou de preparação não satisfaz o RED esperado.

- [x] **Step 3: criar o verificador mínimo.**

Criar scripts/verify.py com o conteúdo proposto abaixo. A importação bootstrap funciona pela pasta do script; a CLI é chamada sem -I, que removeria esse caminho. Os probes internos do bootstrap continuam com -I -B.

```python
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import unittest

import bootstrap


def run(root: Path) -> int:
    if Path(sys.prefix).resolve() != (root / ".venv").resolve():
        print("verify: use this checkout's .venv interpreter", file=sys.stderr)
        return 1
    if bootstrap.run(root, "check") != 0:
        return 1
    loader = unittest.TestLoader()
    try:
        suite = loader.discover(str(root / "tests"), pattern="test_*.py")
    except (ImportError, OSError, ValueError) as error:
        print(f"verify: discovery failed: {error}", file=sys.stderr)
        return 1
    if loader.errors:
        print("verify: discovery failed", file=sys.stderr)
        for error in loader.errors:
            print(error, file=sys.stderr)
        return 1
    count = suite.countTestCases()
    if count == 0:
        print("verify: no tests discovered", file=sys.stderr)
        return 1
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(f"verify: discovered={count} executed={result.testsRun} skipped={len(result.skipped)}")
    skipped_cases = sum(isinstance(test, unittest.TestCase) for test, _ in result.skipped)
    if result.testsRun <= skipped_cases:
        print("verify: no tests executed without skip", file=sys.stderr)
        return 1
    return 0 if result.wasSuccessful() else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the local venv and run all tests")
    parser.parse_args(argv)
    return run(Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    raise SystemExit(main())
```

Os códigos são comportamento da interface; mensagens de diagnóstico podem ganhar clareza durante execução, mantendo a contagem resumida documentada. executed corresponde ao testsRun do unittest, que inclui testes ignorados individualmente; skipped inclui também skips de fixtures de classe/módulo. O código acima é o desenho original. A revisão reproduziu um falso erro com skips de subTest; a versão final desconta somente skips dos casos originais descobertos, por identidade, conforme o registro de execução. scripts/verify.py e tests/test_verify.py são a fonte do comportamento implementado. Falhas esperadas ficam cobertas por subprocessos reais; não usar mocks para transformar um ambiente inválido em aprovação.

- [x] **Step 4: executar GREEN, regressão completa e preservação.**

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_verify.py -v
.\.venv\Scripts\python.exe -B scripts/verify.py
.\.venv\Scripts\python.exe -B scripts/bootstrap.py check
git diff --check
```

Esperado: nove testes novos aprovados; suíte completa com os dez testes anteriores e nove novos, sem falha e com skips identificados. O teste de symlink pode continuar ignorado por WinError 1314; não fixar a contagem de skips como condição de sucesso entre máquinas. A contagem não representa número de subTest. Confirmar que hashes da .venv, bootstrap, testes anteriores, pyproject.toml e .gitignore permaneceram iguais ao início. Não apagar ou reconstruir o ambiente do autor para obter aprovação.

Conclusão da tarefa: AC-01 a AC-06 exercitados, comandos/saídas e hashes registrados na especificação. Interromper e diagnosticar falhas antes de iniciar o workflow. Ainda sem commit.

## Task 2: workflow e documentação de uso

**Files:** Create .github/workflows/verify.yml. Modify README.md, docs/development.md, AGENTS.md, specs/0003-verification-ci.md e este plano. Critérios: AC-07 e preparação de AC-08; depende da tarefa 1 aprovada localmente.

**Interfaces:** Consome `python -B scripts/bootstrap.py create` e `.\.venv\Scripts\python.exe -B scripts/verify.py`. Produz um check verify no Actions para PRs e main, com código de saída do verificador preservado.

- [x] **Step 1: conferir os pins oficiais antes de criar o arquivo.**

Refs consultadas em 09/12/2026 via `gh api repos/actions/checkout/git/ref/tags/v7.0.1` e `gh api repos/actions/setup-python/git/ref/tags/v7.1.0`, ambas apontando diretamente a commits:

| Action | Versão | SHA completo |
|---|---|---|
| actions/checkout | v7.0.1 | 3d3c42e5aac5ba805825da76410c181273ba90b1 |
| actions/setup-python | v7.1.0 | 6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 |

As consultas de commits nos repositórios oficiais retornaram esses SHAs. action.yml de ambas declara node24; runner hospedado deve fornecer runtime compatível. O [código de leitura TOML](https://github.com/actions/setup-python/blob/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0/src/utils.ts) lê project.requires-python e valida a expressão via semver em modo loose. O [manifesto oficial](https://github.com/actions/python-versions/blob/main/versions-manifest.json) consultado contém python-3.12.10-win32-x64.zip. Essas são evidências estáticas; seleção exata e instalação ainda dependem da execução real. Não baixar binários ou instalar Actions localmente para simular o runner.

Se o plano for executado em outra data, reconferir a existência dos commits selecionados e as condições gratuitas. Não substituir pins ou Python silenciosamente em caso de indisponibilidade.

- [x] **Step 2: criar o workflow mínimo.**

```yaml
name: Verify

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: true

jobs:
  verify:
    if: ${{ github.event.repository.private == false }}
    runs-on: windows-2025
    timeout-minutes: 10
    defaults:
      run:
        shell: pwsh
    steps:
      - name: Check out source
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Select Python
        uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version-file: pyproject.toml
          architecture: x64
          check-latest: false
      - name: Create project environment
        run: python -B scripts/bootstrap.py create
      - name: Verify environment and tests
        run: .\.venv\Scripts\python.exe -B scripts/verify.py
```

Cada comando nativo fica em step próprio, com o tratamento de código de saída do shell pwsh do Actions. Não acrescentar pip-version, cache ou token pessoal aos inputs das Actions. O Python provisionado pode conter pip; a .venv de testes criada pelo bootstrap será sem pip. O job não publica dados, distribuições ou artefatos.

- [x] **Step 3: revisar o workflow contra AC-07.**

Conferir cada linha contra o contrato da especificação, o YAML acima e a [sintaxe oficial](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax). Conferir SHA, eventos, job.if antes da alocação, runner padrão, permissões, timeout, concorrência e ausência de segredos/cache/upload. Não instalar parser YAML ou actionlint nesta entrega. Inspeção estática não comprova aceitação do workflow pelo GitHub; essa lacuna permanece explícita até AC-08.

Uma alteração do workflow pode mudar seus próprios controles; o arquivo não é um bloqueio administrativo de gastos ou substituto de revisão. Um job ignorado por repositório privado não atesta a suíte.

- [x] **Step 4: atualizar uso e registrar a verificação local final.**

No README e na seção Bootstrap local de docs/development.md, recomendar como comando único:

```powershell
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Preservar a instrução de criação inicial `py -3.12 -B scripts/bootstrap.py create` e o comando check para diagnóstico. Documentar que verify exige a .venv do próprio checkout, falha com zero testes/todos ignorados e exibe skips. Em AGENTS.md, orientar execução de verify ao alterar bootstrap, verificador ou testes, após comprovação do comando. Na especificação, identificar arquivos verificados, contagens observadas, comando, retorno e hashes; registrar CI como escrito e revisado estaticamente, ainda sem execução real. Executar uma vez o comando único na versão final, conferir preservação e git diff --check. Conferir links locais e exemplos Python/TOML com biblioteca padrão; não executar blocos de implementação deste plano como parte da revisão documental.

Conclusão local: AC-01 a AC-07 com evidências apropriadas; AC-08 pendente de publicação autorizada. Nenhum commit automático.

## Publicação e prova remota, após autorizações próprias

- [x] Apresentar o diff consolidado e os resultados locais; solicitar autorização específica para um commit da FND-003, com arquivos e título concretos. Somente após o aceite, criar e conferir o commit.
- [x] Solicitar envio da branch; antes de enviar, revalidar visibilidade pública. Somente após o aceite, fazer push.
- [x] Solicitar abertura de PR para main; após o aceite, abrir PR e observar a execução disparada por pull_request. Não tentar workflow_dispatch antes de o arquivo existir na branch padrão.
- [x] Consultar `gh run list --repo Henri-fernandes/banking-data-platform --branch feat/verification-ci` e, para o ID observado, `gh run view ID --repo Henri-fernandes/banking-data-platform --log`. ID é o identificador retornado, não texto literal a executar.
- [x] Registrar URL da execução, evento, SHA do head e SHA efetivamente obtido pelo checkout, sistema/versão Python, status do job e resumo de testes. Em pull_request, checkout padrão pode executar o merge de teste do GitHub, distinto do SHA do head; guardar ambos sem confundir com merge já autorizado.
- [ ] Se a execução falhar ou for ignorada, AC-08 permanece pendente. Diagnosticar dentro do escopo; correções com novos commits/envios exigem suas próprias autorizações. Falta de cota ou versão não autoriza upgrade.
- [x] Após resultado observado e revisão humana, solicitar autorização separada de merge. Registrar a verificação na main somente quando executada; preservar a branch de origem, salvo instrução contrária.

## Cobertura e revisão do plano

| Critério | Etapa e prova planejada |
|---|---|
| AC-01 | Task 1: caller externo, ambiente ausente, global site-packages e configuração incompatível; marcador comprova ausência de importação da suíte |
| AC-02 | Task 1: PASS, asserção falha, RuntimeError, ImportError e load_tests com erro |
| AC-03 | Task 1: pasta vazia/ausente, skip total por método/classe e skip parcial visível |
| AC-04 | Task 1: caminho com espaços, outro cwd e fixture sem tests/test_verify.py |
| AC-05 | Task 1 e final da Task 2: suíte completa, contagem real e skips registrados |
| AC-06 | Task 1 e final da Task 2: snapshots/hash do ambiente e arquivos preservados; nenhuma dependência instalada |
| AC-07 | Task 2: revisão estática dos controles e pins oficiais |
| AC-08 | Publicação: execução real após autorizações de commit, envio e PR |

Revisão do executor: interfaces entre as duas tarefas compatíveis; nenhum subsistema adicional, pacote ou refatoração do bootstrap necessário. Os cinco casos de Review Focus foram incluídos nos testes propostos. O YAML acima é proposta; ainda não há parser ou execução que ateste sua operação. Os códigos de teste e verificador são conteúdo planejado, não evidência de produto executado. Após implementação, scripts e testes versionados serão a fonte de comportamento.

## Handoff

Verificação do plano em 09/12/2026: script transitório executado com `.\.venv\Scripts\python.exe -B -` validou dez Markdown e 47 links/âncoras locais, os dois blocos Python, nove métodos de teste propostos, seis strings completas de fixtures e dois casos montados por concatenação; resultado zero, sem erros. A primeira tentativa da conferência tentou analisar um fragmento de fixture ainda sem seu corpo concatenado; a conferência foi corrigida para analisar casos completos. Não foi falha de teste do produto. Também foram conferidos o escopo de sete documentos, índice vazio, ausência dos três arquivos futuros e igualdade de bootstrap, testes existentes, pyproject.toml e .gitignore com f4c72dc. A suíte do produto e os exemplos propostos não foram executados nesta fase. Revisão do executor, sem revisão independente.

Escopo e plano aceitos pelo responsável em 09/12/2026; resposta “aprovo” à execução das duas tarefas. A preferência de execução sequencial nesta sessão e revisão humana foi preservada. Não há autorização de commit, envio, PR ou merge da FND-003.

## Registro de execução

Plano identificado acima; base f4c72dc, alterações documentais preexistentes preservadas. O registro permanece neste arquivo, dentro do escopo aprovado; não são usados helpers que criem outro workspace ou façam commits automáticos. O método aprovado prevê autoavaliação do executor e revisão humana, sem subagentes.

Pre-flight: Task 1 produz a CLI scripts/verify.py, sem argumentos; Task 2 a consome pelo Python da .venv após bootstrap create. A interface existente bootstrap.run(root, "check") atende à Task 1. Nenhum conflito identificado.

Task 1: em andamento — baseline check válido, CPython 3.12.10; suíte anterior com dez testes, nove aprovados e um skipped por WinError 1314. Inventário e hashes registrados antes da implementação: 861 arquivos da .venv, 12.024.634 bytes; nenhuma dependência instalada.

Task 1: complete — nove falhas RED por implementação ausente, depois nove testes novos aprovados. scripts/verify.py executou a suíte completa: discovered=19 executed=19 skipped=1; código zero, 18 aprovados e symlink real skipped por WinError 1314. Bootstrap check válido. Os 861 arquivos da .venv e hashes dos quatro arquivos preservados permaneceram iguais ao baseline. Sem alteração do bootstrap ou dependências.

Task 2: complete localmente — workflow criado com os pins oficiais reconferidos e repositório ainda PUBLIC. Revisão estática de eventos, condição de visibilidade, permissões, runner, timeout, concorrência e ausência de credenciais pessoais/cache/upload; nenhum parser YAML instalado. Documentação atualizada para o comando único. AC-08 permanece pendente de execução no GitHub após autorizações próprias.

Final review: autoavaliação do executor contra especificação, interfaces, testes, código e workflow; revisão humana preservada como método aprovado. Encontrado um falso erro importante: _SubTest também é TestCase, mas seu skip não representa um método inteiro ignorado. O caso novo em test_partial_skip_is_visible confirmou RED com dois métodos executados, dois subtestes ignorados e resultado indevidamente 1.

Final: Ruling: classificar skips por identidade dos casos originais descobertos, mantendo esses objetos vivos durante o runner, em vez de usar isinstance(TestCase) — atende ao contrato de skips parciais sem depender de tipos privados do unittest; custo se errado: classificação incorreta de aprovação em suítes com skips, coberta pelos testes de método, classe e subtestes.

Final: fixed falso erro de skips parciais — caso de subTest em test_partial_skip_is_visible RED→GREEN; em seguida a suíte completa retornou zero, discovered=19 executed=19 skipped=1. Nenhum achado menor conhecido adiado. Os blocos originais do plano não foram executados novamente; a correção reside nos arquivos de implementação e neste registro.

Após apresentação dos dez arquivos e resultados, o responsável autorizou em 09/12/2026 um commit com o título feat: add shared verification and Windows CI. Revalidação antes de versionar: suíte completa com 18 aprovados e um skipped, hashes e ambiente preservados. Próximo passo permitido: registrar e conferir esse commit; em seguida solicitar autorização de envio da branch. Envio, abertura de PR e merge aguardam autorizações separadas. Evidências e hashes finais estão na especificação.

Publicação posterior: commit ab7ad74 criado, envio e abertura do PR #2 realizados após autorizações separadas. A execução 48426864346, evento pull_request, concluiu com success: CPython 3.12.10 selecionado do pyproject.toml, ambiente criado e 19 testes aprovados, sem skips. O checkout executou o merge de teste 25e02b9ffc7e199ee0d3c97806a9e18277a7cb4d do head ab7ad74 com a base f4c72dc. Isso não integra o PR na main. URL, imagem do runner e comandos estão na especificação; AC-08 atendido nesse alcance.

O responsável autorizou em 09/12/2026 o commit docs: record first successful Windows CI run com os quatro documentos de evidência, sem alterações de código. Próximo passo permitido: registrar e conferir esse commit; depois solicitar autorização de envio. Envio desse novo commit e merge continuam aguardando autorizações próprias; não foram realizados.

Encerramento posterior: commit documental 1efbb44 enviado e PR #2 integrado com autorizações separadas. Merge a457005b91c565ee411680ec60a243ad985894cf, branch de origem preservada e main local atualizada por fast-forward. O run push na main 48428267490 passou com CPython 3.12.10 e 19 testes, sem skips; execução local no merge teve 18 aprovados e um skipped por WinError 1314. Evidências e URLs estão na especificação. Atualizações de encerramento em quatro documentos ficam locais, sem novo commit; versionamento poderá acompanhar a próxima entrega documental mediante autorização própria. Não há implementação de skills autorizada por esta conclusão.
