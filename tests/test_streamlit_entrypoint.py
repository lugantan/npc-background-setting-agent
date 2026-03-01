import frontend.app as frontend_app


def test_frontend_app_exposes_main_entrypoint():
    assert hasattr(frontend_app, "main")
    assert callable(frontend_app.main)
