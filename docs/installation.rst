Installation
============

Requirements
------------

Python 3.11 to 3.15 supported.

Django 5.2 to 6.1 supported.

Installation
------------

1. Install with **pip**:

   .. code-block:: sh

       python -m pip install django-htmx

2. Add django-htmx to your ``INSTALLED_APPS``:

   .. code-block:: python

       INSTALLED_APPS = [
           ...,
           "django_htmx",
           ...,
       ]

3. (Optional) Add the middleware:

   .. code-block:: python

       MIDDLEWARE = [
           ...,
           "django_htmx.middleware.HtmxMiddleware",
           ...,
       ]

   The middleware adds ``request.htmx``, as described in :doc:`middleware`.

4. (Optional) Update your base template to:

   1. Add htmx and the django-htmx extension script to your pages with a :doc:`template tag <template_tags>`, available for Django templates and Jinja2.
   2. Add Django’s CSRF token to all htmx requests, so POST requests work, per :ref:`this tip <tips-csrf-token>`.

   In the typical case, with Django templates:

   .. code-block:: django
      :emphasize-lines: 1,6,8

       {% load django_htmx %}
       <!doctype html>
       <html>
         <head>
           ...
           {% htmx_script %}
         </head>
         <body hx-headers='{"x-csrftoken": "{{ csrf_token }}"}'>
           ...
         </body>
       </html>

   .. note::

      For htmx version 4, use ``hx-headers:inherited`` instead of ``hx-headers`` on the ``<body>`` tag.

Vendored htmx provenance
-----------------------

The installed ``django_htmx/htmx-vendor.json`` records the SPDX license identifier,
npm package and version, and download URL for every bundled third-party htmx script.
Paths are relative to ``static/django_htmx/``, grouped by htmx major version.
Running ``download_htmx.py`` refreshes only the downloaded major's entries.
