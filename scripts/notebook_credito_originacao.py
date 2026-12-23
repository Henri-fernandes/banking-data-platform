"""Gera o notebook Serverless de publicação do plano revisado de originação."""

import databricks_credito_originacao as lote
from databricks_notebook import main


OUTPUT = lote.PLAN.with_name("databricks_credito_originacao_notebook.py")


if __name__ == "__main__":
    main(lote.build_plan, OUTPUT, __doc__, reference_check=lote.check_references)
