import cv2
import numpy as np

def compare_images(img1_path, img2_path):

    img1 = cv2.imread(img1_path)
    img2 = cv2.imread(img2_path)

    if img1 is None or img2 is None:
        return 0

    img1 = cv2.resize(img1, (256,256))
    img2 = cv2.resize(img2, (256,256))

    img1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    img2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

    diff = np.mean((img1 - img2) ** 2)

    similarity = 1 / (1 + diff)

    return similarity