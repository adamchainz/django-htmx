from __future__ import annotations

import json
from uuid import UUID

import pytest
from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpRequest, HttpResponse, StreamingHttpResponse
from django.test import RequestFactory, SimpleTestCase

from django_htmx.http import (
    HttpResponseClientRedirect,
    HttpResponseClientRefresh,
    HttpResponseLocation,
    HttpResponseStopPolling,
    ptag,
    push_url,
    replace_url,
    reselect,
    reswap,
    retarget,
    trigger_client_event,
)


class HttpResponseStopPollingTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponseStopPolling()

        assert response.status_code == 286
        assert response.reason_phrase == "Stop Polling"


class HttpResponseClientRedirectTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponseClientRedirect("https://example.com")

        assert response.status_code == 200
        assert response["HX-Redirect"] == "https://example.com"
        assert "Location" not in response

    def test_fail_preserve_request(self):
        with pytest.raises(ValueError) as exinfo:
            HttpResponseClientRedirect("https://example.com", preserve_request=True)
        assert exinfo.value.args == (
            "The 'preserve_request' argument is not supported for "
            "HttpResponseClientRedirect.",
        )

    def test_repr(self):
        response = HttpResponseClientRedirect("https://example.com")

        assert repr(response) == (
            '<HttpResponseClientRedirect status_code=200, "text/html; '
            + 'charset=utf-8", url="https://example.com">'
        )


class HttpResponseLocationTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponseLocation("/home/")

        assert response.status_code == 200
        assert "Location" not in response
        spec = json.loads(response["HX-Location"])
        assert spec == {"path": "/home/"}

    def test_success_complete(self):
        response = HttpResponseLocation(
            "/home/",
            source="#button",
            event="doubleclick",
            target="#main",
            swap="innerHTML",
            select="#content",
            headers={"year": "2022"},
            values={"banner": "true"},
        )

        assert response.status_code == 200
        assert "Location" not in response
        spec = json.loads(response["HX-Location"])
        assert spec == {
            "path": "/home/",
            "source": "#button",
            "event": "doubleclick",
            "target": "#main",
            "swap": "innerHTML",
            "select": "#content",
            "headers": {"year": "2022"},
            "values": {"banner": "true"},
        }


class HttpResponseClientRefreshTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponseClientRefresh()

        assert response.status_code == 200
        assert response["Content-Type"] == "text/html; charset=utf-8"
        assert response["HX-Refresh"] == "true"


class PtagTests(SimpleTestCase):
    request_factory = RequestFactory()

    @staticmethod
    @ptag(lambda request: "abc123")
    def abc_view(request: HttpRequest) -> HttpResponse:
        return HttpResponse("content")

    @staticmethod
    @ptag(lambda request: None)
    def none_view(request: HttpRequest) -> HttpResponse:
        return HttpResponse("content")

    @staticmethod
    @ptag(lambda request: "abc123")
    def custom_header_view(request: HttpRequest) -> HttpResponse:
        response = HttpResponse("content")
        response["HX-PTag"] = "custom"
        return response

    @staticmethod
    @ptag(lambda request: "abc123")
    async def async_abc_view(request: HttpRequest) -> HttpResponse:
        return HttpResponse("content")

    def test_success_no_tag_sent(self):
        request = self.request_factory.get("/")

        response = self.abc_view(request)

        assert response.status_code == 200
        assert response.content == b"content"
        assert response["HX-PTag"] == "abc123"

    def test_success_tag_match(self):
        request = self.request_factory.get("/", HTTP_HX_PTAG="abc123")

        response = self.abc_view(request)

        assert response.status_code == 304
        assert response.content == b""
        assert response["HX-PTag"] == "abc123"

    def test_success_tag_mismatch(self):
        request = self.request_factory.get("/", HTTP_HX_PTAG="old-value")

        response = self.abc_view(request)

        assert response.status_code == 200
        assert response.content == b"content"
        assert response["HX-PTag"] == "abc123"

    def test_success_none_tag(self):
        request = self.request_factory.get("/", HTTP_HX_PTAG="abc123")

        response = self.none_view(request)

        assert response.status_code == 200
        assert response.content == b"content"
        assert "HX-PTag" not in response

    def test_success_unsafe_method(self):
        request = self.request_factory.post("/", HTTP_HX_PTAG="abc123")

        response = self.abc_view(request)

        assert response.status_code == 200
        assert response.content == b"content"
        assert "HX-PTag" not in response

    def test_success_view_set_header_preserved(self):
        request = self.request_factory.get("/")

        response = self.custom_header_view(request)

        assert response.status_code == 200
        assert response["HX-PTag"] == "custom"

    async def test_success_async_no_tag_sent(self):
        request = self.request_factory.get("/")

        response = await self.async_abc_view(request)

        assert response.status_code == 200
        assert response.content == b"content"
        assert response["HX-PTag"] == "abc123"

    async def test_success_async_tag_match(self):
        request = self.request_factory.get("/", HTTP_HX_PTAG="abc123")

        response = await self.async_abc_view(request)

        assert response.status_code == 304
        assert response.content == b""
        assert response["HX-PTag"] == "abc123"


class PushUrlTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponse()

        response2 = push_url(response, "/index.html")

        assert response2 is response
        assert response["HX-Push-Url"] == "/index.html"

    def test_success_false(self):
        response = HttpResponse()

        response2 = push_url(response, False)

        assert response2 is response
        assert response["HX-Push-Url"] == "false"


class ReplaceUrlTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponse()

        response2 = replace_url(response, "/index.html")

        assert response2 is response
        assert response["HX-Replace-Url"] == "/index.html"

    def test_success_false(self):
        response = HttpResponse()

        response2 = replace_url(response, False)

        assert response2 is response
        assert response["HX-Replace-Url"] == "false"


class ReswapTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponse()

        response2 = reswap(response, "outerHTML")

        assert response2 is response
        assert response["HX-Reswap"] == "outerHTML"


class RetargetTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponse()

        response2 = retarget(response, "#heading")

        assert response2 is response
        assert response["HX-Retarget"] == "#heading"


class ReselectTests(SimpleTestCase):
    def test_success(self):
        response = HttpResponse()

        response2 = reselect(response, "#list")

        assert response2 is response
        assert response["HX-Reselect"] == "#list"


class TriggerClientEventTests(SimpleTestCase):
    def test_fail_bad_after_value(self):
        response = HttpResponse()

        with pytest.raises(ValueError) as exinfo:
            trigger_client_event(
                response,
                "custom-event",
                {},
                after="bad-value",  # type: ignore [arg-type]
            )

        assert exinfo.value.args == (
            "Value for 'after' must be one of: 'receive', 'settle', or 'swap'.",
        )

    def test_fail_header_there_not_json(self):
        response = HttpResponse()
        response["HX-Trigger"] = "broken{"

        with pytest.raises(ValueError) as exinfo:
            trigger_client_event(response, "custom-event", {})

        assert exinfo.value.args == ("'HX-Trigger' value should be valid JSON.",)

    def test_fail_header_there_not_json_object(self):
        response = HttpResponse()
        response["HX-Trigger"] = '["showMessage"]'

        with pytest.raises(ValueError) as exinfo:
            trigger_client_event(response, "custom-event", {})

        assert exinfo.value.args == ("'HX-Trigger' value should be valid JSON.",)

    def test_success_existing_plain_event_name(self):
        response = HttpResponse()
        response["HX-Trigger"] = "showMessage"

        result = trigger_client_event(response, "showConfetti", {"colours": ["purple"]})

        assert result is response
        assert response["HX-Trigger"] == (
            '{"showMessage": {}, "showConfetti": {"colours": ["purple"]}}'
        )

    def test_success_existing_plain_event_names(self):
        response = HttpResponse()
        response["HX-Trigger"] = "showMessage, showBanner"

        trigger_client_event(response, "showConfetti")

        assert response["HX-Trigger"] == (
            '{"showMessage": {}, "showBanner": {}, "showConfetti": {}}'
        )

    def test_success_existing_empty_header(self):
        response = HttpResponse()
        response["HX-Trigger"] = ""

        trigger_client_event(response, "showConfetti")

        assert response["HX-Trigger"] == '{"showConfetti": {}}'

    def test_success(self):
        response = HttpResponse()

        result = trigger_client_event(
            response, "showConfetti", {"colours": ["purple", "red"]}
        )

        assert result is response
        assert (
            response["HX-Trigger"] == '{"showConfetti": {"colours": ["purple", "red"]}}'
        )

    def test_success_no_params(self):
        response = HttpResponse()

        result = trigger_client_event(response, "showConfetti")

        assert result is response
        assert response["HX-Trigger"] == '{"showConfetti": {}}'

    def test_success_streaming(self):
        response = StreamingHttpResponse(iter((b"hello",)))

        result = trigger_client_event(
            response, "showConfetti", {"colours": ["purple", "red"]}
        )

        assert result is response
        assert (
            response["HX-Trigger"] == '{"showConfetti": {"colours": ["purple", "red"]}}'
        )

    def test_success_multiple_events(self):
        response = HttpResponse()

        result1 = trigger_client_event(
            response, "showConfetti", {"colours": ["purple"]}
        )
        result2 = trigger_client_event(response, "showMessage", {"value": "Well done!"})

        assert result1 is response
        assert result2 is response
        assert response["HX-Trigger"] == (
            '{"showConfetti": {"colours": ["purple"]},'
            + ' "showMessage": {"value": "Well done!"}}'
        )

    def test_success_override(self):
        response = HttpResponse()

        trigger_client_event(response, "showMessage", {"value": "That was okay."})
        trigger_client_event(response, "showMessage", {"value": "Well done!"})

        assert response["HX-Trigger"] == '{"showMessage": {"value": "Well done!"}}'

    def test_success_after_settle(self):
        response = HttpResponse()

        trigger_client_event(
            response, "showMessage", {"value": "Great!"}, after="settle"
        )

        assert (
            response["HX-Trigger-After-Settle"]
            == '{"showMessage": {"value": "Great!"}}'
        )

    def test_success_after_swap(self):
        response = HttpResponse()

        trigger_client_event(response, "showMessage", {"value": "Great!"}, after="swap")

        assert (
            response["HX-Trigger-After-Swap"] == '{"showMessage": {"value": "Great!"}}'
        )

    def test_django_json_encoder(self):
        response = HttpResponse()
        uuid_value = UUID("{12345678-1234-5678-1234-567812345678}")

        trigger_client_event(response, "showMessage", {"uuid": uuid_value})

        assert (
            response["HX-Trigger"]
            == '{"showMessage": {"uuid": "12345678-1234-5678-1234-567812345678"}}'
        )

    def test_custom_json_encoder(self):
        class Bean:
            pass

        class BeanEncoder(DjangoJSONEncoder):
            def default(self, o):
                if isinstance(o, Bean):
                    return "bean"

                return super().default(o)

        response = HttpResponse()

        trigger_client_event(
            response,
            "showMessage",
            {
                "a": UUID("{12345678-1234-5678-1234-567812345678}"),
                "b": Bean(),
            },
            encoder=BeanEncoder,
        )

        assert response["HX-Trigger"] == (
            '{"showMessage": {'
            + '"a": "12345678-1234-5678-1234-567812345678",'
            + ' "b": "bean"'
            + "}}"
        )
