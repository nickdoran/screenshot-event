import base64
from pathlib import Path
from utils import is_image, encode_image

# is_image() only looks at the extension
print(is_image("flyer.PNG"), is_image("notes.txt"), is_image("notes.png"))

# The raw PNG bytes: binary, not text
raw = Path("Images/test1.png").read_bytes()
print(raw[:8])           # b'\x89PNG\r\n\x1a\n' (the PNG header)
print(list(raw[:3]))     # [137, 80, 78]

# Base64 builds NEW bytes that use only safe characters
enc = base64.b64encode(raw)
print(type(enc), enc[:4], list(enc[:4]))   # bytes, b'iVBO', [105, 86, 66, 79]

# .decode() relabels them as a str
print(type(enc.decode("utf-8")))

# The final data URL, and the ~33% size increase
url = encode_image("Images/test1.png")
print(url[:60])
print(len(raw), "bytes ->", len(url), "characters")

# The round trip is lossless
print(base64.b64decode(enc) == raw)   # True
