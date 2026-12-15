"""One full-resolution BGR matcher for live workflows, sample probes and MCP."""
import math


def _same_position(source, template, mask, check):
    """Find a byte-identical patch, including flat and low-contrast inputs.

    Floating-point template correlation can mistake a one-level difference for a
    perfect hit. Each mismatch supplies a pixel that eliminates *all* locations
    which disagree there. No location that could be an exact match is removed.
    """
    import cv2
    import numpy as np
    h,w=template.shape[:2]
    rows,cols=source.shape[0]-h+1,source.shape[1]-w+1
    candidates=None
    for channel in cv2.split(template):
        lo,hi,left,right=cv2.minMaxLoc(channel,mask=mask)
        for x,y in (left,right):
            check()
            color=tuple(map(int,template[y,x]))
            hits=cv2.inRange(source[y:y+rows,x:x+cols],color,color)
            candidates=hits if candidates is None else cv2.bitwise_and(candidates,hits,dst=candidates)
            if not cv2.countNonZero(candidates):
                return None
        if hi-lo>=16:
            break
    while True:
        check()
        _,valid,_,(x,y)=cv2.minMaxLoc(candidates)
        if not valid:
            return None
        patch=source[y:y+h,x:x+w]
        if cv2.norm(patch,template,cv2.NORM_INF,mask)==0:
            return x,y
        diff=np.max(cv2.absdiff(patch,template),axis=2)
        _,_,_,(dx,dy)=cv2.minMaxLoc(diff,mask=mask)
        color=tuple(map(int,template[dy,dx]))
        other=cv2.inRange(source[dy:dy+rows,dx:dx+cols],color,color)
        cv2.bitwise_and(candidates,other,dst=candidates)


def match(image,templates,*,check=lambda:None):
    """Score the closest patch per template by 1 - RGB RMS error / 255.

    The mask is binary, using the same alpha cutoff as the standard engine.
    Recompute the final error on the actual samples, never on a downsampled copy.
    """
    import cv2
    from .services.recognition import _local_qimage_to_bgr
    source=_local_qimage_to_bgr(image)
    if source is None:
        return {"error":"无法读取原始像素"}
    hits,closest=[],None
    for item in templates:
        check()
        template=item.get("bgr")
        if template is None:
            return {"error":"缺少彩色模板，请重新加载图片"}
        h,w=template.shape[:2]
        if h>source.shape[0] or w>source.shape[1]:
            continue
        mask=item.get("mask")
        count=w*h if mask is None else cv2.countNonZero(mask)
        if not count:
            return {"error":"模板完全透明，请重新选取"}
        threshold=float(item.get("threshold",1.))
        point=_same_position(source,template,mask,check) if threshold>=1 and (h,w)!=source.shape[:2] else None
        if point is None:
            # TM_SQDIFF is defined even on black patches, unlike the normalized variant.
            if (h,w)==source.shape[:2]:
                x=y=0
            else:
                scores=cv2.matchTemplate(source,template,cv2.TM_SQDIFF,mask=mask)
                _,_,(x,y),_=cv2.minMaxLoc(scores)
                del scores
            error=cv2.norm(source[y:y+h,x:x+w],template,cv2.NORM_L2,mask)
            score=max(0.,1.-error/(255.*math.sqrt(3*count)))
            if threshold<1 and .996<score<1 and (h,w)!=source.shape[:2]:
                # Correlation roundoff may hide a better, exact location.
                point=_same_position(source,template,mask,check)
        if point is not None:
            x,y=point
            score=1.
        result=dict(name=item.get("name",""),score=score,threshold=threshold,rect=(x,y,w,h))
        if closest is None or score>closest["score"]:
            closest=result
        if score>=threshold:
            hits.append(result)
    hits.sort(key=lambda r:-r["score"])
    return dict(best_any=closest,best_hit=hits[0] if hits else None,hits=hits,
                no_hit_reason="" if hits else "未达到相似度" if closest else "模板大于识别范围")
