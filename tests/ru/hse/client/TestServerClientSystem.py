import os
import time
import requests
import pytest
from subprocess import Popen, PIPE, TimeoutExpired
from shutil import which
from pathlib import Path
from uuid import uuid4

from ru.hse.client.Client import Client


def _wait_for_api(timeout_s: float = 12) -> None:
    # Jetty opens the port before Javalin registers the routes.
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            response = requests.post(
                "http://127.0.0.1:7000/login",
                json={"login": "readiness", "password": "probe"},
                timeout=1,
            )
        except (requests.ConnectionError, requests.Timeout):
            time.sleep(0.1)
            continue
        if response.status_code == 200 and response.text.split("|")[0].isdigit():
            return
        time.sleep(0.1)
    raise RuntimeError("Login API did not become ready")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"

        java = which("java")
        if java is None:
            raise RuntimeError("Java is required for system tests")
        with Popen(
            [java, "-jar", jar_path.name], cwd=server_dir, stdin=PIPE, text=True
        ) as process:
            try:
                _wait_for_api()
                yield "local-server"
            finally:
                try:
                    process.communicate("stop\n", timeout=5)
                except TimeoutExpired:
                    process.kill()
                    process.wait()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        # arrange
        rand_value = uuid4().hex[:12]
        login = f"loginRegisterCorrect_{rand_value}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert type(account.active_session) is int

        assert self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        rand_value = uuid4().hex[:12]
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        assert self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert type(account.active_session) is int

        assert self.client.logout(account)
