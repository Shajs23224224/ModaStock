"""Local/staging acceptance smoke, only against disposable loopback data.

Requires Playwright Chromium; starts no server. Uses known seeded demo fixtures.
Never execute this write test against a live deployment.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

PASSWORD = "qa-only-not-production-2026"
SKU = "DEMO-CAM001-M-NEG"


def login(page, email, password):
    page.get_by_label("Correo electrónico").fill(email)
    page.get_by_label("Contraseña").fill(password)
    page.get_by_role("button", name="Iniciar sesión", exact=True).click()
    expect(page.get_by_role("heading", name="Resumen general")).to_be_visible(timeout=20000)
    expect(page.get_by_text("Unidades disponibles", exact=True)).to_be_visible(timeout=20000)


def nav(page, name):
    page.locator("nav").get_by_role("button", name=name, exact=True).click()


def inventory_row(page):
    page.get_by_label("Buscar producto, referencia o SKU").fill(SKU)
    row = page.get_by_role("row").filter(has_text=SKU)
    expect(row).to_have_count(1, timeout=15000)
    return row


def move(page, row, direction, quantity, reason):
    row.get_by_role("button", name="Movimiento", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Operación").select_option(direction)
    dialog.get_by_label("Cantidad", exact=True).fill(str(quantity))
    dialog.get_by_label("Motivo").fill(reason)
    dialog.get_by_role("button", name="Confirmar movimiento").click()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--web", default="http://127.0.0.1:8080")
    parser.add_argument("--output", default="/tmp/modastock-e2e.json")
    args = parser.parse_args()
    assert urlparse(args.web).hostname in {"127.0.0.1", "localhost", "::1"}, "Disposable loopback only"
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM_EXECUTABLE") or None)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page = context.new_page()
        page.goto(args.web)
        expect(page.get_by_role("heading", name="Qué bueno verte de nuevo")).to_be_visible()
        login(page, "demo@modastock.app", PASSWORD)
        results.append("login-manager-dashboard")
        nav(page, "Inventario")
        row = inventory_row(page)
        initial = int(row.locator("td").nth(2).inner_text().replace(".", ""))
        move(page, row, "IN", 3, "QA entrada")
        expect(page.get_by_role("status").filter(has_text="Movimiento confirmado")).to_be_visible()
        expect(row.locator("td").nth(2)).to_have_text(str(initial + 3))
        move(page, row, "OUT", 2, "QA salida")
        expect(page.get_by_role("status").filter(has_text="Movimiento confirmado")).to_be_visible()
        expect(row.locator("td").nth(2)).to_have_text(str(initial + 1))
        results.append("browser-in-out-stock")
        move(page, row, "OUT", initial+2, "QA insuficiente")
        expect(page.get_by_role("alert").first).to_be_visible()
        expect(row.locator("td").nth(2)).to_have_text(str(initial+1))
        results.append("reject-insufficient-stock")
        row.get_by_role("button", name="Conteo", exact=True).click()
        dialog=page.get_by_role("dialog")
        dialog.get_by_label("Cantidad contada").fill("2")
        dialog.get_by_label("Motivo").fill("QA conteo")
        dialog.get_by_role("button", name="Confirmar movimiento").click()
        expect(page.get_by_role("status").filter(has_text="Movimiento confirmado")).to_be_visible()
        expect(row.locator("td").nth(2)).to_have_text("2")
        nav(page, "Movimientos")
        page.get_by_label("Buscar producto, referencia o SKU").fill(SKU)
        expect(page.get_by_text("QA conteo", exact=True)).to_be_visible()
        results.append("adjustment-and-history")
        nav(page, "Notificaciones")
        alert=page.locator(".notification-entry").filter(has_text=SKU)
        expect(alert).to_have_count(1)
        alert.get_by_role("button", name="Marcar leída").click()
        # Read alerts sort after unread ones and may move to a later page.
        expect(alert.get_by_role("button", name="Marcar leída")).to_have_count(0)
        results.append("notification-read")
        nav(page, "Proveedores")
        page.get_by_role("button", name="Nuevo proveedor").click()
        dialog=page.get_by_role("dialog")
        dialog.get_by_label("Nombre", exact=True).fill("Proveedor QA")
        dialog.get_by_role("button", name="Guardar").click()
        expect(page.get_by_role("row").filter(has_text="Proveedor QA")).to_be_visible()
        results.append("supplier-management")
        nav(page, "Reportes")
        page.get_by_label("Producto, referencia o SKU").fill(SKU)
        expect(page.get_by_role("row").filter(has_text=SKU)).to_be_visible()
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="Exportar CSV").click()
        data=Path(downloaded.value.path()).read_text(encoding="utf-8-sig")
        assert any(SKU in r for r in csv.reader(io.StringIO(data)))
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="Exportar PDF").click()
        assert Path(downloaded.value.path()).read_bytes().startswith(b"%PDF")
        results.append("csv-and-pdf-download")
        page.get_by_role("button", name="Ver guía").click()
        expect(page.get_by_role("heading", name="Guía de usuario")).to_be_visible()
        results.append("help-guide")
        page.get_by_role("button", name="Cerrar sesión", exact=True).click()
        expect(page.get_by_role("heading", name="Qué bueno verte de nuevo")).to_be_visible()
        page.get_by_role("button", name="¿Primera vez aquí? Crear una cuenta").click()
        page.get_by_label("Nombre completo").fill("Operador QA")
        page.get_by_label("Correo electrónico").fill("staff-qa@example.com")
        page.get_by_label("Contraseña").fill(PASSWORD)
        page.get_by_role("button", name="Crear cuenta", exact=True).click()
        expect(page.get_by_role("heading", name="Resumen general")).to_be_visible(timeout=20000)
        expect(page.locator("nav").get_by_role("button", name="Proveedores")).to_have_count(0)
        expect(page.locator("nav").get_by_role("button", name="Usuarios y roles")).to_have_count(0)
        nav(page, "Reportes")
        page.get_by_label("Producto, referencia o SKU").fill(SKU)
        expect(page.get_by_text("Sin resultados.", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Exportar PDF")).to_have_count(0)
        results.append("staff-role-restrictions")
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_role("button", name="Abrir menú").click()
        nav(page, "Inventario")
        expect(page.get_by_role("heading", name="Inventario", exact=True)).to_be_visible()
        page.get_by_label("Buscar producto, referencia o SKU").fill(SKU)
        expect(page.get_by_role("row").filter(has_text=SKU)).to_have_count(0)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2"), "mobile viewport overflow"
        results.append("mobile-navigation")
        context.close()
        browser.close()
    Path(args.output).write_text(json.dumps({"passed": results, "count": len(results)}, indent=2)+"\n")
    print("E2E passed:", ", ".join(results))


if __name__ == "__main__":
    main()
