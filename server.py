"""
server.py
---------
Secondary entry point providing compatibility for 'python server.py'.
Imports and runs the Flask application defined in app.py.
"""

from app import app
import config


def main():
    """
    Launch the Flask development server using configuration constants.

    Returns
    -------
    None
    """
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)


if __name__ == "__main__":
    main()
