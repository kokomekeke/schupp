## Build
~~~bash
python -m pip install -U build  
python -m build
~~~

## függőségek telepítése
python_backend mappában
pip install -e .

## Érdemes linxon venv-ből indítani (Windowson a pycharm ezt megoldja linuxon vscode-ot használok)
source .venv/bin/activate

## Futtatás
~~~bash
uvicorn quote_backend.api:app
~~~
Debug mode:
~~~bash
PYTHONPATH=src uvicorn quote_backend.api:app --reload --log-level debug
~~~

**Van egy futtató bash script is ez ugyanzt futtatja mint az előző kódok a jövőben majd ezt fogom bővíteni**  
~~~bash
./start_backend.sh
~~~

## elérés
> http://127.0.0.1:8000/docs

## Használat
A docs swagger UI-on belül a  
**/v1/tender/analyze**  
API endpoint-nak meg lehet adni tetszőleges pdf-et ami a munkaleírást tartalmazza. (jelenleg ezek a /kapott_fileok mappában találhatóak egyelőre ezekre van tesztelve)  

### Eredmények
Az eredmények a **generater_resulst** mappába kerülnek

### Debug
A debug üzenetek a **debug_llm** és a **debug_pipeline** mappákba kerülnek automatikusan formátum *<date_time_id_mode_attempt_num_type>.json*


