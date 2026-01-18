"""For base64 encoding"""
import base64

def get_image(index: int):
    """Returns: An data url with the image in base64 inside of it"""
    with open(f"./Images/test{index}.png", 'rb') as image_file:
        image_bytes = image_file.read()

    image_base64 = base64.b64encode(image_bytes).decode('utf-8')

    image_url = f"data:image/png;base64,{image_base64}"

    return image_url
