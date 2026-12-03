"""Start AirTrack.

Run with:  python main.py
"""

import logging
import os

from gui import AirTrackGUI


def main():
    # keep the database, backup, and log next to the program files
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    logging.basicConfig(filename="airtrack.log", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    logging.info("AirTrack started")

    app = AirTrackGUI()
    app.mainloop()

    logging.info("AirTrack closed")


if __name__ == "__main__":
    main()
