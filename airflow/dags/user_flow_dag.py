from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta

from python_data_generator.user_flow import make_session, UserFlow

def run_user_flow():
    session = make_session()
    uf = UserFlow(session)
    uf.generate_user_flow()

default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "retries": 0,
    "retry_delay": timedelta(seconds=5),
}

with DAG(
    "user_flow_dag",
    default_args=default_args,
    description="Runs user_flow.py every 10 seconds",
    schedule_interval=timedelta(seconds=10),
    start_date=datetime(2025, 11, 22),
    catchup=False,
    max_active_runs=1,
) as dag:

    run_task = PythonOperator(
        task_id="run_user_flow_task",
        python_callable=run_user_flow,
    )
