"""Conservative review gate for a large scan hidden by a native header.

This detects direct image XObjects, not every nested form or table structure.
Image geometry is a review signal, never verification of financial values.
"""


def native_pages(reader):
    texts, mixed = [], []
    for number, page in enumerate(reader.pages, 1):
        resources = page.get('/Resources', {})
        resources = resources.get_object() if hasattr(resources, 'get_object') else resources
        objects = resources.get('/XObject', {})
        objects = objects.get_object() if hasattr(objects, 'get_object') else objects
        crop = page.cropbox
        left, bottom, right, top = map(float, [crop.left, crop.bottom, crop.right, crop.top])
        area = max(0, right-left) * max(0, top-bottom)
        largest = [0.0]

        def visitor(operator, operands, matrix, _text_matrix):
            if operator != b'Do' or not operands or area <= 0:
                return
            value = objects.get(operands[0])
            if value is None:
                return
            value = value.get_object()
            if value.get('/Subtype') != '/Image':
                return
            a,b,c,d,e,f = map(float, matrix)
            points = [(e,f),(a+e,b+f),(c+e,d+f),(a+c+e,b+d+f)]
            x1=max(left,min(x for x,_ in points));x2=min(right,max(x for x,_ in points))
            y1=max(bottom,min(y for _,y in points));y2=min(top,max(y for _,y in points))
            largest[0] = max(largest[0], max(0,x2-x1)*max(0,y2-y1)/area)

        text = ' '.join((page.extract_text(visitor_operand_before=visitor) or '').split())
        texts.append(text)
        if text and len(text) <= 160 and largest[0] >= .5:
            mixed.append(number)
    return texts, mixed
