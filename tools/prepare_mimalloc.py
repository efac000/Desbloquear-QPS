"""Stage pinned mimalloc 2.1.7 source with upstream warning fix 01503df7f3bb9bc46c74d67bc5060552f9f66ded (MIT).
Source checkout remains untouched. See https://github.com/microsoft/mimalloc/issues/919.
"""
from pathlib import Path
import shutil,sys
src,dest=map(Path,sys.argv[1:])
shutil.copytree(src/"src",dest,dirs_exist_ok=True)
f=dest/"segment.c"
s=f.read_text(encoding="utf-8")
declaration="  const bool is_abandoned = (segment->thread_id == 0); // mi_segment_is_abandoned(segment);"
before="  mi_segment_t* const segment = _mi_ptr_segment(slice);\n"+declaration+"\n"
after="  // otherwise coalesce the span and add to the free span queues\n"
assert s.count(before)==1 and s.count(after)==1
s=s.replace(before,"  mi_segment_t* const segment = _mi_ptr_segment(slice);\n").replace(after,after+declaration+"\n")
f.write_text(s,encoding="utf-8",newline="\n")
print("PASS: upstream mimalloc warning correction applied to build copy")
