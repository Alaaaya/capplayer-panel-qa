"""Strict visual proof of the self-generated AVC fixture, not UI animation."""
def colorbar_row(image):
    expected=[(190,190,190),(190,190,0),(0,190,190),(0,190,0),(190,0,190),(190,0,0),(0,0,190)]
    width,height=image.size
    for step in range(10,66,2):
        y=height*step//100
        actual=[image.getpixel((int(width*(2*i+1)/14),y)) for i in range(7)]
        if all(max(abs(a-b) for a,b in zip(rgb,want))<65 for rgb,want in zip(actual,expected)):
            return y
    return None
def clock_crop(image):
    width,height=image.size
    media_height=min(height,width*9/16)
    top=(height-media_height)/2
    return image.crop((int(width*20/640),int(top+media_height*298/360),int(width*275/640),int(top+media_height*342/360)))
def clock_changes(images):
    result=[]
    for first,second in zip(images,images[1:]):
        pixels=sum(1 for a,b in zip(clock_crop(first).getdata(),clock_crop(second).getdata()) if max(abs(x-y) for x,y in zip(a,b))>35)
        result.append(pixels)
    return result
