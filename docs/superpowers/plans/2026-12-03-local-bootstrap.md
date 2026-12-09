# FND-002 Local Bootstrap Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Conferir ou criar o ambiente local especificado sem instalar pacotes nem substituir uma .venv existente.

**Architecture:** Uma entrada CLI usa configuração TOML, inspeciona o ambiente e cria o destino somente quando ausente. Funções internas recebem a raiz para permitir testes temporários; a CLI deriva a raiz da localização do próprio script e não aceita destino arbitrário.

**Tech Stack:** CPython final 3.12.10, biblioteca padrão, venv, tomllib, argparse, subprocess e unittest; Windows como ambiente inicialmente validado.

**Spec:** [FND-002: bootstrap local](../../../specs/0002-local-bootstrap.md). Plano aprovado pelo responsável em 03/12/2026 para execução sequencial nesta sessão. Os blocos conservam a proposta aprovada; os arquivos de implementação e testes são agora a fonte de comportamento. Evidências estão no registro de execução abaixo e na especificação.

## Global Constraints

- Implementação e verificação estão autorizadas pelo aceite do plano; revisão humana, commit e envio permanecem etapas separadas.
- Versão exigida: CPython final 3.12.10, obtida de project.requires-python = "==3.12.10".
- A primeira implementação aceitará apenas a restrição exata ==X.Y.Z.
- O único destino será .venv na raiz desse checkout; não haverá opção de destino arbitrário.
- Não invocar ensurepip, pip, instaladores ou rede.
- Criar com with_pip=False, system_site_packages=False, clear=False, upgrade=False e upgrade_deps=False.
- A inspeção do interpretador usará subprocesso com lista de argumentos, timeout de 15 segundos e opções -I -B, sem shell intermediário.
- Retornar código 0 em sucesso, 1 em falha operacional/configuração e 2 em uso incorreto da interface.
- Preservar .gitignore, configurações globais, Friedman e o conteúdo da .venv existente.
- Não criar CI, hooks, src/banking_data/, skills ou infraestrutura nesta entrega.
- Não criar logs em disco, mover ambientes ou renormalizar arquivos em massa.
- Commit e envio exigem autorizações específicas, sem reutilizar as concedidas à FND-01.

## Review Focus

1. Configuração ausente, truncada ou com tipos inesperados: erro antes de qualquer escrita; testes da tarefa 1.
2. Destino existente ou redirecionado: preservar conteúdo e rejeitar arquivo/link/junction; testes da tarefa 1.
3. Inspeção que trava, falha ou devolve outro ambiente: código 1 sem traceback e timeout limitado; testes da tarefa 1.
4. Caminhos com espaços e execução fora da raiz: continuar usando o checkout do script; teste real da tarefa 1.
5. Falha após criação parcial: preservar o destino e recusar recuperação automática; teste simulado da tarefa 1.

## Preparação e limites de execução

- [x] Confirmar autorização para implementar, método escolhido e alterações presentes com git status --short --branch.
- [x] Preservar as alterações documentais já existentes: AGENTS.md, README.md, docs/development.md, specs/0001-foundation.md, specs/0002-local-bootstrap.md e este plano.
- [x] Usar um executor sequencial. Como não há trabalhos paralelos, propor branch local feat/local-bootstrap no checkout atual; ela separa o histórico, não o filesystem ou permissões. Se for exigido um worktree, apresentar antes como levar os documentos ainda não commitados e preparar seu interpretador, sem copiar .venv.
- [x] Após aprovação desse método, executar git switch -c feat/local-bootstrap, se o nome estiver livre; não sobrescrever branch existente. Nenhum worktree é criado por este plano.
- [x] Conferir o Python com .\.venv\Scripts\python.exe -I -B -c "import sys; print(sys.implementation.name, sys.version_info[:3])".
- [x] Registrar inventário de caminhos e hashes da .venv existente e hash de .gitignore antes dos comandos finais, sem salvar esse inventário no repositório.

A escolha de branch explicita o isolamento limitado deste incremento, que tem um executor e usa diretórios temporários para os testes destrutivos. Não se trata de sandbox. Não executar create sobre uma .venv ausente do checkout do autor nesta entrega: o teste real de criação ocorrerá somente em área temporária. No checkout do autor, create deve apenas reutilizar o ambiente previamente conferido.

## Tarefa 1: bootstrap com testes de contrato

**Files:** criar pyproject.toml, .gitattributes, scripts/bootstrap.py e tests/test_bootstrap.py. Nenhuma dependência ou arquivo de produto adicional.

**Interfaces:** a CLI consome pyproject.toml na raiz e o destino fixo .venv. Produz código de saída e mensagem em stdout/stderr. Funções internas propostas: load_version(root: Path) -> tuple[int, int, int], reject_link(path: Path) -> None, inspect_environment(target: Path, expected: tuple[int, int, int]) -> None, run(root: Path, mode: str) -> int e main(argv: list[str] | None = None) -> int.

- [x] **Passo 1: escrever a configuração e os testes antes do bootstrap.**

Conteúdo de pyproject.toml:

~~~toml
[project]
name = "banking-data-platform"
version = "0.1.0.dev0"
requires-python = "==3.12.10"
dependencies = []
~~~

Conteúdo de .gitattributes:

~~~gitattributes
* text=auto
*.md text eol=lf
*.py text eol=lf
*.toml text eol=lf
/.gitignore text eol=lf
/.gitattributes text eol=lf
~~~

Conteúdo proposto de tests/test_bootstrap.py:

~~~python
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "bootstrap.py"


def snapshot(root: Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*") if p.is_file()
    }


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bdp bootstrap ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "checkout with spaces"
        (self.root / "scripts").mkdir(parents=True)
        shutil.copyfile(SCRIPT, self.root / "scripts" / "bootstrap.py")
        self.config = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        (self.root / "pyproject.toml").write_text(self.config, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("bdp_bootstrap_test", SCRIPT)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def cli(self, mode, cwd=None):
        return subprocess.run(
            [sys.executable, "-I", "-B",
             str(self.root / "scripts" / "bootstrap.py"), mode],
            cwd=cwd, capture_output=True, text=True, timeout=60,
        )

    def call_run(self, mode):
        with contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            return self.module.run(self.root, mode)

    def fake_environment(self):
        target = self.root / ".venv"
        executable = target / ("Scripts/python.exe" if sys.platform == "win32"
                               else "bin/python")
        executable.parent.mkdir(parents=True)
        executable.write_bytes(b"probe fixture, never executed")
        (target / "pyvenv.cfg").write_text(
            "include-system-site-packages = false\n", encoding="utf-8")
        return target, executable

    def test_invalid_configs_preserve_checkout(self):
        configs = [None, "[", "", "[project]\nrequires-python = 12\n",
                   '[project]\nrequires-python = ">=3.12"\n']
        for content in configs:
            with self.subTest(content=content):
                config = self.root / "pyproject.toml"
                if config.exists():
                    config.unlink()
                if content is not None:
                    config.write_text(content, encoding="utf-8")
                before = snapshot(self.root)
                result = self.cli("create")
                self.assertEqual(result.returncode, 1)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(snapshot(self.root), before)
                self.assertFalse((self.root / ".venv").exists())

    def test_incompatible_caller(self):
        config = self.root / "pyproject.toml"
        config.write_text(self.config.replace("==3.12.10", "==0.0.0"),
                          encoding="utf-8")
        before = snapshot(self.root)
        self.assertEqual(self.cli("create").returncode, 1)
        self.assertEqual(snapshot(self.root), before)

    def test_missing_check_and_invalid_usage(self):
        before = snapshot(self.root)
        self.assertEqual(self.cli("check").returncode, 1)
        self.assertEqual(self.cli("unknown").returncode, 2)
        self.assertEqual(snapshot(self.root), before)

    def test_invalid_existing_destination_is_preserved(self):
        target = self.root / ".venv"
        target.write_bytes(b"existing file")
        before = snapshot(self.root)
        self.assertEqual(self.cli("create").returncode, 1)
        self.assertEqual(snapshot(self.root), before)
        target.unlink()
        target.mkdir()
        (target / "sentinel").write_bytes(b"preserve directory")
        before = snapshot(self.root)
        self.assertEqual(self.cli("create").returncode, 1)
        self.assertEqual(snapshot(self.root), before)

    def test_real_create_reuse_and_check_from_other_directory(self):
        self.assertEqual(self.cli("create").returncode, 0)
        target = self.root / ".venv"
        executable = target / ("Scripts/python.exe" if sys.platform == "win32"
                               else "bin/python")
        probe = subprocess.run(
            [str(executable), "-I", "-B", "-c",
             "import importlib.metadata as m; assert not list(m.distributions())"],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(probe.returncode, 0, probe.stderr)
        before = snapshot(self.root)
        self.assertEqual(self.cli("create").returncode, 0)
        self.assertEqual(self.cli("check", cwd=self.root.parent).returncode, 0)
        self.assertEqual(snapshot(self.root), before)

    def test_symlink_is_rejected_when_supported(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "sentinel").write_bytes(b"outside preserved")
        try:
            (self.root / ".venv").symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"real symlink unavailable: {error}")
        before = snapshot(outside)
        self.assertEqual(self.cli("check").returncode, 1)
        self.assertEqual(self.cli("create").returncode, 1)
        self.assertEqual(snapshot(outside), before)

    def test_simulated_junction_is_rejected(self):
        with mock.patch.object(Path, "is_junction", return_value=True):
            self.assertEqual(self.call_run("create"), 1)
        self.assertFalse((self.root / ".venv").exists())

    def test_probe_failures_are_reported(self):
        target, executable = self.fake_environment()
        version = self.module.load_version(self.root)
        valid = dict(implementation="cpython", version=list(version),
                     releaselevel="final", prefix=str(target),
                     base_prefix=str(self.root / "base"))
        failures = [
            subprocess.TimeoutExpired("probe", 15),
            subprocess.CalledProcessError(1, "probe"),
            subprocess.CompletedProcess([], 0, "invalid json", ""),
            subprocess.CompletedProcess([], 0, json.dumps({}), ""),
        ]
        for key, value in [("prefix", str(self.root)),
                           ("base_prefix", str(target)),
                           ("version", [0, 0, 0]), ("releaselevel", "beta"),
                           ("implementation", "other")]:
            failures.append(subprocess.CompletedProcess(
                [], 0, json.dumps({**valid, key: value}), ""))
        before = snapshot(target)
        for result in failures:
            with self.subTest(result=result):
                options = ({"side_effect": result} if isinstance(result, Exception)
                           else {"return_value": result})
                with mock.patch.object(self.module.subprocess, "run",
                                       **options) as probe:
                    self.assertEqual(self.call_run("check"), 1)
                    args, kwargs = probe.call_args
                    self.assertEqual(args[0][:3],
                                     [str(executable), "-I", "-B"])
                    self.assertEqual(kwargs["timeout"], 15)
                    self.assertFalse(kwargs.get("shell", False))
                self.assertEqual(snapshot(target), before)

    def test_global_packages_and_incomplete_structure_are_rejected(self):
        target, executable = self.fake_environment()
        for cfg in ["", "include-system-site-packages = true\n"]:
            with self.subTest(cfg=cfg):
                (target / "pyvenv.cfg").write_text(cfg, encoding="utf-8")
                with mock.patch.object(self.module.subprocess, "run") as probe:
                    self.assertEqual(self.call_run("check"), 1)
                    probe.assert_not_called()
        executable.unlink()
        self.assertEqual(self.call_run("check"), 1)

    def test_simulated_partial_creation_is_preserved(self):
        target = self.root / ".venv"
        def fail(path):
            Path(path).mkdir()
            (Path(path) / "sentinel").write_bytes(b"partial creation")
            raise OSError("simulated creation failure")
        with mock.patch.object(self.module.venv.EnvBuilder, "create",
                               side_effect=fail):
            self.assertEqual(self.call_run("create"), 1)
        before = snapshot(target)
        self.assertEqual(self.call_run("create"), 1)
        self.assertEqual(snapshot(target), before)


if __name__ == "__main__":
    unittest.main()
~~~

- [x] **Passo 2: executar o teste e observar falha por bootstrap ausente.**

Comando: .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_bootstrap.py -v

Esperado nesta etapa: falha ligada à ausência de scripts/bootstrap.py. Se o comando não encontrar testes, corrigir a descoberta antes de implementar; zero testes não é sucesso.

- [x] **Passo 3: implementar scripts/bootstrap.py.**

Proposta completa para a primeira implementação; ajustar somente quando uma evidência ou revisão justificar, preservando o contrato:

~~~python
from __future__ import annotations

import argparse
import configparser
import json
from pathlib import Path
import re
import subprocess
import sys
import venv

try:
    import tomllib
except ImportError:
    tomllib = None


class BootstrapError(Exception):
    pass


def load_version(root: Path) -> tuple[int, int, int]:
    if tomllib is None:
        raise BootstrapError("Python 3.11+ is required to read configuration")
    with (root / "pyproject.toml").open("rb") as stream:
        expression = tomllib.load(stream)["project"]["requires-python"]
    match = re.fullmatch(r"==([0-9]+)\.([0-9]+)\.([0-9]+)", expression) \
        if isinstance(expression, str) else None
    if match is None:
        raise BootstrapError("requires-python must be exactly ==X.Y.Z")
    return tuple(int(part) for part in match.groups())


def reject_link(path: Path) -> None:
    if path.is_symlink() or path.is_junction():
        raise BootstrapError("environment destination is a link or junction")


def inspect_environment(target: Path, expected: tuple[int, int, int]) -> None:
    reject_link(target)
    executable = target / ("Scripts/python.exe" if sys.platform == "win32"
                           else "bin/python")
    config_path = target / "pyvenv.cfg"
    if not target.is_dir() or not config_path.is_file() or not executable.is_file():
        raise BootstrapError("environment structure is missing or incomplete")
    config = configparser.ConfigParser(interpolation=None)
    config.read_string("[venv]\n" + config_path.read_text(encoding="utf-8"))
    if config.get("venv", "include-system-site-packages", fallback="").lower() \
            != "false":
        raise BootstrapError("global site-packages must be disabled")
    code = (
        "import json,sys; print(json.dumps({"
        "'implementation':sys.implementation.name,"
        "'version':list(sys.version_info[:3]),"
        "'releaselevel':sys.version_info.releaselevel,"
        "'prefix':sys.prefix,'base_prefix':sys.base_prefix}))"
    )
    result = subprocess.run(
        [str(executable), "-I", "-B", "-c", code],
        check=True, capture_output=True, text=True, timeout=15, shell=False,
    )
    data = json.loads(result.stdout)
    if data["implementation"] != "cpython" or data["version"] != list(expected) \
            or data["releaselevel"] != "final":
        raise BootstrapError("environment interpreter is incompatible")
    prefix, base = Path(data["prefix"]).resolve(), Path(data["base_prefix"]).resolve()
    if prefix != target.resolve() or prefix == base:
        raise BootstrapError("interpreter is not isolated in this checkout")


def run(root: Path, mode: str) -> int:
    try:
        expected = load_version(root)
        if sys.implementation.name != "cpython" \
                or tuple(sys.version_info[:3]) != expected \
                or sys.version_info.releaselevel != "final":
            raise BootstrapError("calling interpreter is incompatible")
        target = root / ".venv"
        reject_link(target)
        created = False
        if not target.exists():
            if mode == "check":
                raise BootstrapError("environment is absent; use create")
            venv.EnvBuilder(
                with_pip=False, system_site_packages=False, clear=False,
                upgrade=False, upgrade_deps=False,
            ).create(target)
            created = True
        inspect_environment(target, expected)
        version = ".".join(map(str, expected))
        print(f"{mode}: {'created' if created else 'valid'} CPython {version}")
        return 0
    except (BootstrapError, OSError, ValueError, KeyError, TypeError,
            configparser.Error, subprocess.SubprocessError) as error:
        print(f"{mode}: error: {error}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check or create the local venv")
    parser.add_argument("mode", choices=("check", "create"))
    args = parser.parse_args(argv)
    return run(Path(__file__).resolve().parents[1], args.mode)


if __name__ == "__main__":
    raise SystemExit(main())
~~~

- [x] **Passo 4: repetir o comando de testes e tratar falhas relevantes.**

Esperado: dez métodos de teste descobertos; nenhum erro ou falha. O teste de symlink real pode ser skipped se o Windows não permitir criá-lo. Nesse caso, registrar a limitação e o teste simulado de junction separadamente, sem alegar validação operacional completa de links.

Os testes reais usam diretórios temporários criados pela suíte; nenhum deles apaga, renomeia ou recria o ambiente do autor. Os testes simulados identificados no nome cobrem falhas e junction; as respostas da inspeção também são simuladas para testar timeout, formato e identidade incorretos.

**Gate da tarefa:** validar AC-01 a AC-10 contra os testes acima; não contabilizar apenas a existência dos arquivos. Se houver alteração necessária na proposta de código, registrar o motivo. Nenhum commit automático.

## Tarefa 2: conferir o ambiente do autor e documentar o resultado

**Files:** modificar README.md, docs/development.md, AGENTS.md e specs/0002-local-bootstrap.md. Atualizar este plano com passos realizados e limitações. Manter a evidência histórica em docs/evidence/2026-12-02-environment.md.

**Interfaces:** consome a CLI e suíte da tarefa 1. Produz comandos documentados, resultado das verificações e handoff para revisão. Não cria uma interface adicional.

- [x] **Passo 1: executar check no checkout do autor.**

Comando: .\.venv\Scripts\python.exe -B scripts/bootstrap.py check

Esperado: código 0 e mensagem check: valid CPython 3.12.10. Falha interrompe a entrega; não autoriza reparar o ambiente.

- [x] **Passo 2: verificar reutilização e preservação.**

Conferir previamente que .venv existe. Capturar inventário de caminhos e hashes de seus arquivos; executar .\.venv\Scripts\python.exe -B scripts/bootstrap.py create; esperar código 0 e create: valid CPython 3.12.10. Comparar inventário e hashes antes/depois, incluindo os comandos de check. Qualquer alteração exige investigação; não apagar conteúdo para obter sucesso. Conferir também o hash original de .gitignore.

- [x] **Passo 3: atualizar os documentos com os resultados efetivamente obtidos.**

README deve apontar para check e para os testes. docs/development deve registrar a origem do interpretador, execução por caminho explícito, ausência de instalação de pacotes e proibição de concorrência durante create. Para um checkout sem .venv, documentar py -3.12 -B scripts/bootstrap.py create e a recusa de patch incompatível. AGENTS deve apontar para comandos existentes, sem copiar seus resultados. A especificação deve separar testes reais, simulações, skips e revisão independente pendente.

- [x] **Passo 4: executar a verificação final.**

Comandos:

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_bootstrap.py -v
.\.venv\Scripts\python.exe -B scripts/bootstrap.py check
git diff --check
git status --short --branch
~~~

Inspecionar também novos arquivos, links locais e configuração TOML, pois git diff --check sozinho não cobre arquivos ainda não rastreados. Confirmar ausência de CI, instalações ou alterações fora do escopo. Testes em Windows não comprovam suporte a Linux.

- [ ] **Passo 5: apresentar o conteúdo para revisão independente do responsável.**

Recomendação: execução sequencial nesta sessão e revisão humana antes do commit, compatível com o escopo pequeno e sem novas chamadas de modelo por iniciativa do executor. Se o responsável escolher revisão por outro agente, definir escopo e autorização antes da delegação. A revisão do próprio executor não será registrada como independente.

- [x] **Passo 6: solicitar autorização específica de commit, somente depois da revisão.**

Título candidato: feat: add reproducible local Python bootstrap. Informar todos os arquivos, incluindo os documentos pendentes anteriores que seguirem no mesmo commit. Não executar git add ou commit antes da autorização correspondente. O envio permanece uma autorização posterior.

## Cobertura e handoff do plano

| Critério | Caso ou gate |
|---|---|
| AC-01 | test_invalid_configs_preserve_checkout |
| AC-02 | test_incompatible_caller |
| AC-03 e AC-06 | test_real_create_reuse_and_check_from_other_directory; hashes na tarefa 2 |
| AC-04 | test_missing_check_and_invalid_usage |
| AC-05 | Criação real e ausência de distribuições no ambiente temporário |
| AC-07 | Destinos inválidos, symlink real quando permitido e junction simulada |
| AC-08 | Falhas de probe e criação parcial simuladas |
| AC-09 | Checkout com espaços e check executado de outro diretório |
| AC-10 | unittest, biblioteca padrão, inspeção dos comandos e limites de execução |

A inspeção estática do plano deve conferir sintaxe dos blocos Python/TOML e correspondência entre nomes de funções, testes e critérios. Isso não executa nem comprova o bootstrap. Os blocos de código são proposta de implementação; depois da execução, scripts/bootstrap.py e seus testes passam a ser a fonte de comportamento, enquanto o plano conserva o registro histórico.

Em 03/12/2026, a conferência do planejamento validou oito Markdown e 30 links locais, fez parse dos dois blocos Python com ast.parse e do bloco TOML com tomllib, e identificou dez métodos de teste e as cinco funções internas declaradas. A revisão do executor conferiu AC-01 a AC-10 contra a matriz acima. Os testes e o bootstrap não foram executados; não houve revisão independente. Nenhum arquivo de implementação foi criado, nem houve instalação, branch, worktree, commit ou envio.

## Registro de execução

Plano: docs/superpowers/plans/2026-12-03-local-bootstrap.md. Base: 6bb943f. Método aprovado: executor sequencial nesta sessão, branch feat/local-bootstrap no checkout atual, sem worktree ou subagentes. Os registros ficam neste plano, dentro do escopo documental aprovado, sem criar ferramentas auxiliares ou arquivos de infraestrutura.

Pre-flight: a tarefa 1 produz check/create e códigos 0/1/2; a tarefa 2 consome esses mesmos comandos e o interpretador existente. Interfaces compatíveis; nenhum conflito funcional identificado.

Ruling: verificar a existência do bootstrap com assert antes de preparar a fixture de testes. O primeiro RED gerou dez erros de arquivo ausente; a asserção tornou o RED explícito em dez falhas, sem alterar o comportamento esperado nem enfraquecer os testes. Custo se a decisão estiver errada: a mensagem de preparação pode precisar de ajuste, sem impacto no contrato do bootstrap.

Task 1: complete — configuração, atributos de linha, testes e bootstrap criados; unittest com dez testes, nove aprovados e um skipped (symlink real, WinError 1314). Criação real sem pacotes em diretório temporário e reutilização idempotente verificadas. Junction e falhas de probe/criação são simuladas.

Task 2: verificação e documentação concluídas — check e create retornaram código zero, preservando os 861 arquivos e 12.024.634 bytes da .venv e o .gitignore. A suíte completa descobriu dez testes: nove aprovados e um skipped. A verificação estática conferiu oito Markdown, 35 links locais e o escopo de dez arquivos da entrega; git diff --check retornou zero. Inventário e hashes agregados antes/depois estão na especificação. Revisão humana e autorização de commit continuam pendentes.

Final review: autoavaliação do executor sobre script, testes, documentação e critérios AC-01 a AC-10, sem achado funcional pendente. Não equivale a revisão independente. O conteúdo foi apresentado ao responsável e o commit foi autorizado em 09/12/2026; não foi registrado relatório técnico independente. Nenhum item menor conhecido foi adiado.

Revalidação em 09/12/2026: nove testes aprovados, um skipped por WinError 1314, check válido e os 861 arquivos da .venv preservados. Script e testes mantêm os hashes registrados na especificação. O responsável autorizou avançar com o commit solicitado, de título feat: add reproducible local Python bootstrap, incluindo os dez arquivos apresentados.

Encerramento em 09/12/2026: commit cafe90a, envio da branch feat/local-bootstrap, PR #1 e merge f4c72dc realizados após autorizações separadas. Suíte no merge: nove aprovados e um skipped; bootstrap check válido. Evidências e continuidade estão no [handoff FND-002](../../../specs/0002-local-bootstrap.md#handoff).
