# list_cameras.py
# Shows each working camera with its number so we know which one to use.
# Press any key to go to the next camera.

import sys
import cv2

found = []
for number in range(6):
    if sys.platform.startswith("win"):
        camera = cv2.VideoCapture(number, cv2.CAP_DSHOW)
    else:
        camera = cv2.VideoCapture(number)

    ok, frame = camera.read() if camera.isOpened() else (False, None)
    camera.release()
    if not ok:
        continue

    found.append(number)
    print("Camera", number, "works")
    cv2.putText(frame, "Camera %d - press any key" % number, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    cv2.imshow("Camera check", frame)
    cv2.waitKey(0)

cv2.destroyAllWindows()
print("Working cameras:", found if found else "none (check the cable and privacy settings)")
