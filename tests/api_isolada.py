import os
import unittest

for chave, valor in {
    "POSTGRES_USER": "test", "POSTGRES_PASSWORD": "test", "POSTGRES_DB": "test",
    "JWT_SECRET_KEY": "api-isolada-test-only-secret-key-000000",
}.items():
    os.environ.setdefault(chave, valor)

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db, import_models
from app.core.security import criar_token_acesso, settings
from app.main import app
from app.models.usuario import Usuario


class ApiComBancoIsolado(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        engine = engine.execution_options(schema_translate_map={"app": None})
        self.addCleanup(engine.dispose)

        @event.listens_for(engine, "connect")
        def preparar_sqlite(conexao, _):
            conexao.create_function("btrim", 1, str.strip, deterministic=True)
            conexao.execute("PRAGMA foreign_keys=ON")

        @event.listens_for(engine, "before_cursor_execute", retval=True)
        def ids_autoincrementais(_conn, _cursor, sql, params, _contexto, _muitos):
            if sql.lstrip().startswith("CREATE TABLE"):
                sql = sql.replace("BIGINT", "INTEGER")
            return sql, params

        import_models()
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            db.add_all([Usuario(id=i, nome=f"Conta {i}", email=f"{i}@example.com", senha_hash="teste") for i in (1, 2)])
            db.commit()

        def sessao():
            with Session(engine) as db:
                yield db

        app.dependency_overrides[get_db] = sessao
        self.addCleanup(app.dependency_overrides.pop, get_db)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def entrar(self, usuario_id):
        self.client.cookies.set(settings.auth_cookie_name, criar_token_acesso(usuario_id))
