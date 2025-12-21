API Usage
=========

Authentication
--------------

Register a new user
~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

    curl -X POST "http://localhost:8000/auth/register" \
      -H "Content-Type: application/json" \
      -d '{
        "email": "user@example.com",
        "password": "secure_password123"
      }'

Login
~~~~~

.. code-block:: bash

    curl -X POST "http://localhost:8000/auth/login" \
      -H "Content-Type: application/x-www-form-urlencoded" \
      -d "username=user@example.com&password=secure_password123"

The response will include an access token:

.. code-block:: json

    {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "bearer"
    }

Contact Management
------------------

Create a contact
~~~~~~~~~~~~~~~~

.. code-block:: bash

    curl -X POST "http://localhost:8000/contacts/" \
      -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
      -H "Content-Type: application/json" \
      -d '{
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@example.com",
        "phone": "+1-555-0123",
        "birthday": "1990-01-15",
        "additional_data": "Friend from college"
      }'

Get all contacts
~~~~~~~~~~~~~~~~

.. code-block:: bash

    curl -X GET "http://localhost:8000/contacts/" \
      -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

Search contacts
~~~~~~~~~~~~~~~

.. code-block:: bash

    curl -X GET "http://localhost:8000/contacts/search/?query=john" \
      -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

Get upcoming birthdays
~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

    curl -X GET "http://localhost:8000/contacts/birthdays/" \
      -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

Using Swagger UI
----------------

For easier testing, use the interactive Swagger UI:

1. Open http://localhost:8000/docs
2. Click **"Authorize"** button
3. Enter credentials:

   * username: your email
   * password: your password

4. Click **"Authorize"** and then **"Close"**
5. Now all requests will include the authentication token automatically
