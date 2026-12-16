

# Insfraestrutura

@app.get("/health", include_in_schema=False)
def verificar_saude():
    with SessionLocal() as session:
        session.execute(text("SELECT 1"))
    return {"status": "ok"}

