"""
Test suite para la funcionalidad de carga masiva de badges (retos)
Endpoints probados:
- GET /api/badges/template - Descarga plantilla Excel
- GET /api/badges/image-specs - Especificaciones de imagen
- POST /api/badges/bulk-upload - Carga masiva desde Excel
- POST /api/badges/{badge_id}/image - Subida individual de imagen
"""
import pytest
import requests
import os
import io
import zipfile
from PIL import Image

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Credenciales de prueba
ADMIN_EMAIL = "admin@pilates.studio"
ADMIN_PASSWORD = "admin123"
ALUMNO_EMAIL = "testalumno@test.com"
ALUMNO_PASSWORD = "test123"


@pytest.fixture(scope="module")
def admin_token():
    """Obtener token de admin para pruebas"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"No se pudo autenticar como admin: {response.status_code}")


@pytest.fixture(scope="module")
def alumno_token():
    """Obtener token de alumno para pruebas de acceso denegado"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ALUMNO_EMAIL,
        "password": ALUMNO_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"No se pudo autenticar como alumno: {response.status_code}")


@pytest.fixture(scope="module")
def test_category(admin_token):
    """Crear categoría de prueba para bulk upload"""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = requests.post(f"{BASE_URL}/api/badges/categories", 
                            json={"nombre": "TEST_BulkCategory"},
                            headers=headers)
    if response.status_code in [200, 201]:
        cat = response.json()
        yield cat
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/categories/{cat['category_id']}", headers=headers)
    else:
        yield None


@pytest.fixture(scope="module")
def test_family(admin_token):
    """Crear familia de prueba para bulk upload"""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = requests.post(f"{BASE_URL}/api/badges/families", 
                            json={"nombre": "TEST_BulkFamily"},
                            headers=headers)
    if response.status_code in [200, 201]:
        fam = response.json()
        yield fam
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/families/{fam['family_id']}", headers=headers)
    else:
        yield None


def create_test_excel(rows_data):
    """Crear archivo Excel de prueba con openpyxl"""
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Retos"
    
    # Headers
    headers = ["nombre", "descripcion", "condicion", "dificultad", "tipo_requisito", 
               "valor_requisito", "categoria", "familia", "orden_familia", "imagen", "activo"]
    for col, h in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=h)
    
    # Description row (row 2)
    for col in range(1, 12):
        ws.cell(row=2, column=col, value="descripcion")
    
    # Data rows (starting from row 3)
    for row_idx, row_data in enumerate(rows_data, 3):
        for col, val in enumerate(row_data, 1):
            ws.cell(row=row_idx, column=col, value=val)
    
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def create_test_png(width=100, height=100, size_kb=None):
    """Crear imagen PNG de prueba con Pillow"""
    img = Image.new('RGBA', (width, height), color=(255, 0, 0, 255))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf


def create_test_zip(files_dict):
    """Crear archivo ZIP de prueba con imágenes"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for filename, content in files_dict.items():
            if isinstance(content, io.BytesIO):
                content.seek(0)
                zf.writestr(filename, content.read())
            else:
                zf.writestr(filename, content)
    buf.seek(0)
    return buf


class TestImageSpecs:
    """Pruebas para GET /api/badges/image-specs"""
    
    def test_get_image_specs_returns_json(self):
        """GET /api/badges/image-specs devuelve especificaciones de imagen"""
        response = requests.get(f"{BASE_URL}/api/badges/image-specs")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "max_size_kb" in data, "Falta max_size_kb"
        assert "max_width" in data, "Falta max_width"
        assert "max_height" in data, "Falta max_height"
        assert "format" in data, "Falta format"
        assert "description" in data, "Falta description"
        
        # Verificar valores esperados
        assert data["max_size_kb"] == 500, f"max_size_kb debería ser 500, es {data['max_size_kb']}"
        assert data["max_width"] == 512, f"max_width debería ser 512, es {data['max_width']}"
        assert data["max_height"] == 512, f"max_height debería ser 512, es {data['max_height']}"
        assert data["format"] == "PNG", f"format debería ser PNG, es {data['format']}"
        print(f"✓ Image specs: {data}")


class TestDownloadTemplate:
    """Pruebas para GET /api/badges/template"""
    
    def test_download_template_requires_auth(self):
        """GET /api/badges/template requiere autenticación"""
        response = requests.get(f"{BASE_URL}/api/badges/template")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ Template requiere autenticación")
    
    def test_download_template_requires_admin(self, alumno_token):
        """GET /api/badges/template requiere rol admin/superadmin"""
        headers = {"Authorization": f"Bearer {alumno_token}"}
        response = requests.get(f"{BASE_URL}/api/badges/template", headers=headers)
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Template requiere rol admin")
    
    def test_download_template_success(self, admin_token):
        """GET /api/badges/template devuelve archivo Excel válido"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/badges/template", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        # Verificar content-type
        content_type = response.headers.get("Content-Type", "")
        assert "spreadsheet" in content_type or "excel" in content_type.lower() or "octet-stream" in content_type, \
            f"Content-Type inesperado: {content_type}"
        
        # Verificar que es un archivo Excel válido
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(response.content))
        
        # Verificar hojas
        assert "Retos" in wb.sheetnames, "Falta hoja 'Retos'"
        assert "Instrucciones" in wb.sheetnames, "Falta hoja 'Instrucciones'"
        
        # Verificar headers en hoja Retos
        ws = wb["Retos"]
        expected_headers = ["nombre", "descripcion", "condicion", "dificultad", "tipo_requisito", 
                          "valor_requisito", "categoria", "familia", "orden_familia", "imagen", "activo"]
        actual_headers = [cell.value for cell in ws[1][:11]]
        assert actual_headers == expected_headers, f"Headers incorrectos: {actual_headers}"
        
        print(f"✓ Template descargado correctamente con hojas: {wb.sheetnames}")


class TestBulkUpload:
    """Pruebas para POST /api/badges/bulk-upload"""
    
    def test_bulk_upload_requires_auth(self):
        """POST /api/badges/bulk-upload requiere autenticación"""
        excel = create_test_excel([["Test", "Desc", "", "Fácil", "checkins", 1, "", "", 0, "", "SI"]])
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files)
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ Bulk upload requiere autenticación")
    
    def test_bulk_upload_requires_admin(self, alumno_token):
        """POST /api/badges/bulk-upload requiere rol admin/superadmin"""
        headers = {"Authorization": f"Bearer {alumno_token}"}
        excel = create_test_excel([["Test", "Desc", "", "Fácil", "checkins", 1, "", "", 0, "", "SI"]])
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Bulk upload requiere rol admin")
    
    def test_bulk_upload_valid_data_success(self, admin_token):
        """POST /api/badges/bulk-upload con datos válidos crea badges"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Crear Excel con datos válidos
        rows = [
            ["TEST_BulkBadge1", "Descripción del badge 1", "Condición", "Fácil", "checkins", 5, "", "", 0, "", "SI"],
            ["TEST_BulkBadge2", "Descripción del badge 2", "", "Medio", "racha", 3, "", "", 0, "", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        # Verificar que no hay errores
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert not has_errors, "No debería haber errores con datos válidos"
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "count" in data, "Falta count en respuesta"
        assert data["count"] == 2, f"Deberían crearse 2 badges, se crearon {data['count']}"
        print(f"✓ Bulk upload exitoso: {data}")
        
        # Cleanup - eliminar badges creados
        badges_response = requests.get(f"{BASE_URL}/api/badges/", headers=headers)
        if badges_response.status_code == 200:
            badges = badges_response.json()
            for badge in badges:
                if badge["nombre"].startswith("TEST_BulkBadge"):
                    requests.delete(f"{BASE_URL}/api/badges/{badge['badge_id']}/", headers=headers)
    
    def test_bulk_upload_missing_required_fields_returns_errors(self, admin_token):
        """POST /api/badges/bulk-upload con campos faltantes devuelve Excel con errores"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Crear Excel con campos faltantes
        rows = [
            ["", "Descripción sin nombre", "", "Fácil", "checkins", 1, "", "", 0, "", "SI"],  # Sin nombre
            ["TEST_SinDesc", "", "", "Fácil", "checkins", 1, "", "", 0, "", "SI"],  # Sin descripción
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        # Verificar que hay errores
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert has_errors, "Debería haber errores con campos faltantes"
        
        # Verificar que devuelve Excel
        content_type = response.headers.get("Content-Type", "")
        assert "spreadsheet" in content_type or "excel" in content_type.lower() or "octet-stream" in content_type, \
            f"Debería devolver Excel, Content-Type: {content_type}"
        
        print("✓ Bulk upload con campos faltantes devuelve Excel con errores")
    
    def test_bulk_upload_invalid_dificultad_returns_errors(self, admin_token):
        """POST /api/badges/bulk-upload con dificultad inválida devuelve errores"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        rows = [
            ["TEST_InvalidDif", "Descripción", "", "INVALIDO", "checkins", 1, "", "", 0, "", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert has_errors, "Debería haber errores con dificultad inválida"
        print("✓ Bulk upload con dificultad inválida devuelve errores")
    
    def test_bulk_upload_invalid_tipo_requisito_returns_errors(self, admin_token):
        """POST /api/badges/bulk-upload con tipo_requisito inválido devuelve errores"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        rows = [
            ["TEST_InvalidReq", "Descripción", "", "Fácil", "INVALIDO", 1, "", "", 0, "", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert has_errors, "Debería haber errores con tipo_requisito inválido"
        print("✓ Bulk upload con tipo_requisito inválido devuelve errores")
    
    def test_bulk_upload_nonexistent_category_returns_errors(self, admin_token):
        """POST /api/badges/bulk-upload con categoría inexistente devuelve errores"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        rows = [
            ["TEST_BadCat", "Descripción", "", "Fácil", "checkins", 1, "CategoriaQueNoExiste", "", 0, "", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert has_errors, "Debería haber errores con categoría inexistente"
        print("✓ Bulk upload con categoría inexistente devuelve errores")
    
    def test_bulk_upload_nonexistent_family_returns_errors(self, admin_token):
        """POST /api/badges/bulk-upload con familia inexistente devuelve errores"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        rows = [
            ["TEST_BadFam", "Descripción", "", "Fácil", "checkins", 1, "", "FamiliaQueNoExiste", 0, "", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert has_errors, "Debería haber errores con familia inexistente"
        print("✓ Bulk upload con familia inexistente devuelve errores")
    
    def test_bulk_upload_image_without_zip_returns_errors(self, admin_token):
        """POST /api/badges/bulk-upload con imagen referenciada pero sin ZIP devuelve errores"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        rows = [
            ["TEST_NoZip", "Descripción", "", "Fácil", "checkins", 1, "", "", 0, "imagen.png", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert has_errors, "Debería haber errores cuando se referencia imagen sin ZIP"
        print("✓ Bulk upload con imagen sin ZIP devuelve errores")
    
    def test_bulk_upload_with_valid_category_and_family(self, admin_token, test_category, test_family):
        """POST /api/badges/bulk-upload con categoría y familia válidas funciona"""
        if not test_category or not test_family:
            pytest.skip("No se pudieron crear categoría/familia de prueba")
        
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        rows = [
            ["TEST_WithCatFam", "Descripción con cat y fam", "", "Difícil", "progresivo", 5, 
             "TEST_BulkCategory", "TEST_BulkFamily", 1, "", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert not has_errors, "No debería haber errores con categoría y familia válidas"
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["count"] == 1, f"Debería crearse 1 badge, se crearon {data['count']}"
        print(f"✓ Bulk upload con categoría y familia válidas: {data}")
        
        # Cleanup
        badges_response = requests.get(f"{BASE_URL}/api/badges/", headers=headers)
        if badges_response.status_code == 200:
            badges = badges_response.json()
            for badge in badges:
                if badge["nombre"] == "TEST_WithCatFam":
                    requests.delete(f"{BASE_URL}/api/badges/{badge['badge_id']}/", headers=headers)
    
    def test_bulk_upload_with_images_in_zip(self, admin_token):
        """POST /api/badges/bulk-upload con imágenes en ZIP funciona"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Crear imagen de prueba
        test_img = create_test_png(100, 100)
        
        # Crear ZIP con la imagen
        zip_file = create_test_zip({"test_image.png": test_img})
        
        rows = [
            ["TEST_WithImage", "Badge con imagen", "", "Fácil", "individual", 0, "", "", 0, "test_image.png", "SI"],
        ]
        excel = create_test_excel(rows)
        
        files = {
            "file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            "images": ("images.zip", zip_file, "application/zip")
        }
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert not has_errors, "No debería haber errores con imagen válida en ZIP"
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["count"] == 1, f"Debería crearse 1 badge"
        print(f"✓ Bulk upload con imagen en ZIP: {data}")
        
        # Verificar que el badge tiene icono custom
        badges_response = requests.get(f"{BASE_URL}/api/badges/", headers=headers)
        if badges_response.status_code == 200:
            badges = badges_response.json()
            for badge in badges:
                if badge["nombre"] == "TEST_WithImage":
                    assert badge["icono_tipo"] == "custom", "El badge debería tener icono_tipo='custom'"
                    assert "/api/static/badge_images/" in badge["icono"], "El icono debería apuntar a static"
                    # Cleanup
                    requests.delete(f"{BASE_URL}/api/badges/{badge['badge_id']}/", headers=headers)
                    break


class TestIndividualImageUpload:
    """Pruebas para POST /api/badges/{badge_id}/image"""
    
    @pytest.fixture
    def test_badge(self, admin_token):
        """Crear badge de prueba para subir imagen"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.post(f"{BASE_URL}/api/badges/", json={
            "nombre": "TEST_ImageUploadBadge",
            "descripcion": "Badge para probar subida de imagen",
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "individual",
            "requisito_valor": 0,
            "dificultad": "1",
            "activo": True
        }, headers=headers)
        
        if response.status_code in [200, 201]:
            badge = response.json()
            yield badge
            # Cleanup
            requests.delete(f"{BASE_URL}/api/badges/{badge['badge_id']}/", headers=headers)
        else:
            pytest.skip(f"No se pudo crear badge de prueba: {response.status_code}")
    
    def test_image_upload_requires_auth(self, test_badge):
        """POST /api/badges/{badge_id}/image requiere autenticación"""
        img = create_test_png(100, 100)
        files = {"file": ("test.png", img, "image/png")}
        response = requests.post(f"{BASE_URL}/api/badges/{test_badge['badge_id']}/image", files=files)
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ Image upload requiere autenticación")
    
    def test_image_upload_requires_admin(self, test_badge, alumno_token):
        """POST /api/badges/{badge_id}/image requiere rol admin"""
        headers = {"Authorization": f"Bearer {alumno_token}"}
        img = create_test_png(100, 100)
        files = {"file": ("test.png", img, "image/png")}
        response = requests.post(f"{BASE_URL}/api/badges/{test_badge['badge_id']}/image", 
                                files=files, headers=headers)
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Image upload requiere rol admin")
    
    def test_image_upload_success(self, test_badge, admin_token):
        """POST /api/badges/{badge_id}/image sube imagen PNG correctamente"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        img = create_test_png(100, 100)
        files = {"file": ("test.png", img, "image/png")}
        
        response = requests.post(f"{BASE_URL}/api/badges/{test_badge['badge_id']}/image", 
                                files=files, headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "icon_url" in data, "Falta icon_url en respuesta"
        assert "/api/static/badge_images/" in data["icon_url"], "URL de icono incorrecta"
        print(f"✓ Image upload exitoso: {data}")
        
        # Verificar que el badge se actualizó
        badge_response = requests.get(f"{BASE_URL}/api/badges/", headers=headers)
        if badge_response.status_code == 200:
            badges = badge_response.json()
            for badge in badges:
                if badge["badge_id"] == test_badge["badge_id"]:
                    assert badge["icono_tipo"] == "custom", "icono_tipo debería ser 'custom'"
                    assert badge["icono"] == data["icon_url"], "icono debería coincidir con icon_url"
                    break
    
    def test_image_upload_rejects_non_png(self, test_badge, admin_token):
        """POST /api/badges/{badge_id}/image rechaza archivos no PNG"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Crear un archivo JPG falso
        img = Image.new('RGB', (100, 100), color='red')
        buf = io.BytesIO()
        img.save(buf, format='JPEG')
        buf.seek(0)
        
        files = {"file": ("test.jpg", buf, "image/jpeg")}
        response = requests.post(f"{BASE_URL}/api/badges/{test_badge['badge_id']}/image", 
                                files=files, headers=headers)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        
        data = response.json()
        assert "PNG" in data.get("detail", ""), f"Mensaje debería mencionar PNG: {data}"
        print("✓ Image upload rechaza archivos no PNG")
    
    def test_image_upload_rejects_oversized_image(self, test_badge, admin_token):
        """POST /api/badges/{badge_id}/image rechaza imágenes mayores a 512x512"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Crear imagen de 600x600
        img = create_test_png(600, 600)
        files = {"file": ("test.png", img, "image/png")}
        
        response = requests.post(f"{BASE_URL}/api/badges/{test_badge['badge_id']}/image", 
                                files=files, headers=headers)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        
        data = response.json()
        assert "512" in data.get("detail", "") or "px" in data.get("detail", ""), \
            f"Mensaje debería mencionar límite de dimensiones: {data}"
        print("✓ Image upload rechaza imágenes mayores a 512x512")
    
    def test_image_upload_nonexistent_badge(self, admin_token):
        """POST /api/badges/{badge_id}/image devuelve 404 para badge inexistente"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        img = create_test_png(100, 100)
        files = {"file": ("test.png", img, "image/png")}
        
        response = requests.post(f"{BASE_URL}/api/badges/nonexistent_badge_id/image", 
                                files=files, headers=headers)
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Image upload devuelve 404 para badge inexistente")


class TestBulkUploadAllDificultadValues:
    """Pruebas para validar todos los valores de dificultad"""
    
    def test_all_valid_dificultad_values(self, admin_token):
        """POST /api/badges/bulk-upload acepta todos los valores válidos de dificultad"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        rows = [
            ["TEST_Dif_Facil", "Desc", "", "Fácil", "checkins", 1, "", "", 0, "", "SI"],
            ["TEST_Dif_Medio", "Desc", "", "Medio", "checkins", 1, "", "", 0, "", "SI"],
            ["TEST_Dif_Dificil", "Desc", "", "Difícil", "checkins", 1, "", "", 0, "", "SI"],
            ["TEST_Dif_Extremo", "Desc", "", "Extremo", "checkins", 1, "", "", 0, "", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert not has_errors, "No debería haber errores con valores de dificultad válidos"
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["count"] == 4, f"Deberían crearse 4 badges, se crearon {data['count']}"
        print(f"✓ Todos los valores de dificultad aceptados: {data}")
        
        # Cleanup
        badges_response = requests.get(f"{BASE_URL}/api/badges/", headers=headers)
        if badges_response.status_code == 200:
            badges = badges_response.json()
            for badge in badges:
                if badge["nombre"].startswith("TEST_Dif_"):
                    requests.delete(f"{BASE_URL}/api/badges/{badge['badge_id']}/", headers=headers)


class TestBulkUploadAllRequisitoValues:
    """Pruebas para validar todos los valores de tipo_requisito"""
    
    def test_all_valid_requisito_values(self, admin_token):
        """POST /api/badges/bulk-upload acepta todos los valores válidos de tipo_requisito"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        rows = [
            ["TEST_Req_Checkins", "Desc", "", "Fácil", "checkins", 5, "", "", 0, "", "SI"],
            ["TEST_Req_Racha", "Desc", "", "Fácil", "racha", 3, "", "", 0, "", "SI"],
            ["TEST_Req_Individual", "Desc", "", "Fácil", "individual", 0, "", "", 0, "", "SI"],
            ["TEST_Req_Progresivo", "Desc", "", "Fácil", "progresivo", 10, "", "", 0, "", "SI"],
            ["TEST_Req_Acumulativo", "Desc", "", "Fácil", "acumulativo", 100, "", "", 0, "", "SI"],
        ]
        excel = create_test_excel(rows)
        files = {"file": ("test.xlsx", excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        response = requests.post(f"{BASE_URL}/api/badges/bulk-upload", files=files, headers=headers)
        
        has_errors = response.headers.get("X-Has-Errors", "false") == "true"
        assert not has_errors, "No debería haber errores con valores de tipo_requisito válidos"
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["count"] == 5, f"Deberían crearse 5 badges, se crearon {data['count']}"
        print(f"✓ Todos los valores de tipo_requisito aceptados: {data}")
        
        # Cleanup
        badges_response = requests.get(f"{BASE_URL}/api/badges/", headers=headers)
        if badges_response.status_code == 200:
            badges = badges_response.json()
            for badge in badges:
                if badge["nombre"].startswith("TEST_Req_"):
                    requests.delete(f"{BASE_URL}/api/badges/{badge['badge_id']}/", headers=headers)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
