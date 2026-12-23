"""Gera o notebook Serverless de publicação do plano revisado de recebimentos."""

import databricks_credito_recebimento as lote
from databricks_notebook import main


OUTPUT = lote.PLAN.with_name("databricks_credito_recebimento_notebook.py")


if __name__ == "__main__":
    main(lote.build_plan, OUTPUT, __doc__)
