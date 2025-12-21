ContactHub API Documentation
============================

Welcome to ContactHub API documentation. This REST API provides contact management
with JWT authentication, email verification, and cloud avatar storage.

Features
--------

* User authentication with JWT tokens
* Email verification system
* Contact CRUD operations
* Search contacts by name or email
* Birthday tracking (upcoming birthdays in next 7 days)
* Avatar upload with Cloudinary
* Rate limiting on sensitive endpoints
* User isolation (users can only access their own contacts)

Contents
--------

.. toctree::
   :maxdepth: 2
   :caption: API Documentation:

   modules/auth
   modules/repositories
   modules/routes
   modules/services
   modules/models

.. toctree::
   :maxdepth: 1
   :caption: Additional Information:

   installation
   api_usage

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
