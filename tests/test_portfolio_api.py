import unittest
from unittest.mock import patch

from app.portfolio_api import MAX_PAGE_SIZE, PortfolioClient


class PortfolioClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_list_projects_normalizes_public_fields(self):
        client = PortfolioClient()
        response = {
            "projects": [
                {
                    "id": 4,
                    "title": "Proyecto",
                    "description": "Descripción",
                    "tipo": "web",
                    "imgPath": "https://example.com/image.png",
                    "ghLink": "",
                    "demoLink": "https://example.com/demo",
                    "isBlog": False,
                }
            ],
            "pagination": {"page": 1, "limit": 10, "total": 1, "pages": 1},
        }

        with patch.object(client, "_get", return_value=response):
            result = await client.list_projects()

        self.assertEqual(result["projects"][0]["id"], 4)
        self.assertEqual(result["projects"][0]["category"], "web")
        self.assertIsNone(result["projects"][0]["repository_url"])
        self.assertTrue(result["projects"][0]["demo_url"])

    async def test_list_articles_excludes_non_published_content(self):
        client = PortfolioClient()
        response = {
            "articles": [
                {
                    "id": 1,
                    "title": "Público",
                    "slug": "publico",
                    "status": "published",
                    "content": "Contenido público",
                    "excerpt": "Resumen",
                },
                {
                    "id": 2,
                    "title": "Borrador",
                    "slug": "borrador",
                    "status": "draft",
                    "content": "No publicar",
                },
            ],
            "pagination": {},
        }

        with patch.object(client, "_get", return_value=response):
            result = await client.list_articles()

        self.assertEqual(len(result["articles"]), 1)
        self.assertNotIn("content", result["articles"][0])
        self.assertEqual(result["articles"][0]["slug"], "publico")

    async def test_rejects_unbounded_page_size(self):
        client = PortfolioClient()

        with self.assertRaisesRegex(ValueError, "page_size"):
            await client.list_projects(page_size=MAX_PAGE_SIZE + 1)


if __name__ == "__main__":
    unittest.main()
