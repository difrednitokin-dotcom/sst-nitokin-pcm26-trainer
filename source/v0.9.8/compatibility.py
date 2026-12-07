"""Build-scoped address profiles. New build statically mapped, not yet runtime validated."""
OLD_HASHES=frozenset(("f6d0de8ef2d13e731143e020571dd191107b485c7f58a62f7e77ffc9813f09d0","9319160884dd5874359156645b2637555e5f16026280403904c9c82c7e7da637"))
NEW_HASHES=frozenset(('da0188c3eaeb6d7321b80de380fd2bf518ee185dbf0eef1840eb1efbe0a5370f','46514683b13e1b416e0581428b3fae536b5acfde256e10ed4464a9d29ab4037c'))
HASHES=OLD_HASHES|NEW_HASHES
NEW_RVAS={
    0xd5c788:0xdf3700,
    0xb73660:0xc04bf0,
    0xb7a288:0xc0ba20,
    0xb7a5a0:0xc0bd40,
    0xb7a470:0xc0bb50,
    0xb7aa88:0xc0d110,
    0xb7c908:0xc0e1f8,
    0xb7c2f0:0xc0dae0,
    0xb175a0:0xba8b80,
    0xb55d18:0xbe74b8,
    0xb53290:0xbe4920,
    0xb551c8:0xbe6a40,
    0xb55ed0:0xbe7670,
    0xb53058:0xbe4800,
}
NEW_GUARDS={
    0x9c150:(0x91620,'4883ec38488b15d520d600488b8a180b0000'),
    0x114820:(0x111710,'488b01baffffffff4885c07428488b80180b00004885c0741c488b80700100004885c074068b9090020000'),
    0x560ded:(0x5de1ef,'4869c3b80b0000488b5c24404881c790ce00004803c7'),
    0xc67b0:(0xbeb70,'4585c074194183f8017525f30f59495cf30f5e0d5c7cba00f30f11494c'),
    0xc6480:(0xbe840,'4883ec58f30f1051540f57c9f30f1041'),
    0xc6510:(0xbe8d0,'4883ec58f30f10515c0f57c9f30f1041'),
    0xc65a0:(0xbe960,'4883ec58f30f1051600f57c9f30f1041'),
    0x56516d:(0x5e250f,'4869c310090000488b5c24404881c780ce00004803c7'),
    0x581320:(0x5fe400,'40534883ec20488d05ebfd6000488bd9'),
    0x581290:(0x5fe370,'40534883ec20ba01000000488bd9e88dc50800488d056efe6000488903'),
    0x6083e7:(0x68a922,'e8a94df4ff90488d0529b25800488903'),
    0x552791:(0x5cf6e1,'8bfa488bf1e81555040090488d05cd8863004889'),
    0x5528c4:(0x5cf814,'89be50040000'),
    0x564439:(0x5e17e9,'488d0560a36200488901'),
    0x564461:(0x5e1811,'488d8b80ce00004c8d0d81c20100ba28090000'),
    0x56452d:(0x5e18df,'4869c328090000488b5c24404881c780ce00004803c7'),
    0x580a39:(0x5fda19,'e852090000488d05bb006100488903'),
    0x580aa1:(0x5fda81,'c7835004000002000000'),
    0x1154a0:(0x112420,'48895c240848896c2410574883ec20488bd9'),
    0x1ed900:(0x1fa640,'4883ec384c8b81e0030000498bc8498b40088078190075173950207d064883c010eb03488bc8488b008078190074e98079190075183b51207c13493bc8740e488b4128f30f104020'),
    0x1ed990:(0x1fa6d0,'4883ec384c8b81e0030000498bc8498b40088078190075173950207d064883c010eb03488bc8488b008078190074e98079190075183b51207c13493bc8740e488b4128f30f10404c'),
    0xe55a0:(0xdf990,'40534883ec30498bc9e892eefaff8bd0488d0d1916ae008bd8e802fbffff85c00f84ba000000488b0d433dd100488b91080b0000488b8a881f0000488b91e0030000488bc2488b4a0880791900751890'),
    0x1ed243:(0x1f9e21,'8b88780e000083f901742a83f9027425'),
    0x1ed278:(0x1f9e56,'443b7d7f7431'),
    0x1ed2e1:(0x1f9ebf,'488d055aaa9e0048890648c74618000080bfc7464c000080bfc74620000080bfc746280000c842c746249a99993e'),
    0x1ed30f:(0x1f9eed,'4c89b6980000004889bea0000000'),
    0x1dce8b:(0x1e789b,'4489411066c741140000'),
    0x217ded:(0x22b32f,'488d0582c19b00498907'),
    0x1ed3ad:(0x1f9f9a,'448978204889702848893848897808488978'),
    0xe5620:(0xdfa10,'f30f104828f30f5e0dc76db800'),
    0xb67618:(0xc667e4,'0000c842'),
    0x114bd2:(0x111ac2,'488b8b900100008bd0488b8398010000'),
    0x114bee:(0x111ade,'488b04d1488983b8920000'),
    0x115502:(0x112482,'488b80780200004885c074038b780c'),
    0x11534a:(0x1122ca,'8b5208488b4c2460e81923f8'),
    0x20edea:(0x22134c,'488d05ed569c00'),
    0x2197cc:(0x22cf2c,'488d053da79b00'),
    0x1e314b:(0x1ef1fb,'488d05fe559f0048890633c0488986a000000048'),
    0x1e31aa:(0x1ef25b,'4889be98000000'),
    0x5d05f3:(0x650913,'8b9718080000488bc8'),
    0x57b5e0:(0x5f8840,'8b861808000083e805660f6ec0'),
    0xf0396:(0xec756,'488b80080b0000488b88302000004c8b89c00300004c8b81b8030000'),
    0xf03b7:(0xec777,'498b00395804751280781401750c80780e0075060fbe400c03d0'),
}
def select_profile(digest):
    if digest in OLD_HASHES:return 'legacy'
    if digest in NEW_HASHES:return 'patch8'
    return None

def describe(digest):
    p=select_profile(digest)
    if p=='legacy':return '1.10.5.668 / 1.11.3.694','25827667 / 26323369'
    if p=='patch8':return '1.12.0.706','26869579'
    return None,None

def exact_aob_diagnostics(path,signatures):
    """Read-only disk scan for unknown DLLs. Not permission to write."""
    try:
        from pathlib import Path
        import struct
        p=Path(path)
        if not 0<p.stat().st_size<=128*1024*1024:return None
        raw=p.read_bytes();off=struct.unpack_from('<I',raw,60)[0]
        if raw[:2]!=b'MZ' or raw[off:off+4]!=b'PE\0\0':return None
        n=struct.unpack_from('<H',raw,off+6)[0];table=off+24+struct.unpack_from('<H',raw,off+20)[0];text=None
        for i in range(n):
            name,vs,va,size,pos=struct.unpack_from('<8sIIII',raw,table+i*40)
            if name.rstrip(b'\0')==b'.text' and pos+size<=len(raw):text=raw[pos:pos+size];break
        if text is None:return None
        unique=ambiguous=missing=0
        for a,h in signatures.items():
            if a==0xb67618:continue # data literal, not a code pattern
            v=bytes.fromhex(h);first=text.find(v)
            if first<0:missing+=1
            elif text.find(v,first+1)<0:unique+=1
            else:ambiguous+=1
        return dict(unique=unique,ambiguous=ambiguous,missing=missing)
    except (OSError,ValueError,struct.error):return None


def code_layout_fingerprint(path):
    """Strict equivalent-image detection; only PE metadata/resource contents may differ.
    Every non-resource section, layout field and non-resource directory must match.
    Does not grant permission to arbitrary signature matches.
    """
    import struct,hashlib
    from pathlib import Path
    try:
        p=Path(path)
        if not 0<p.stat().st_size<=128*1024*1024:return None
        b=p.read_bytes();pe=struct.unpack_from('<I',b,60)[0];opt=pe+24
        if b[:2]!=b'MZ' or b[pe:pe+4]!=b'PE\0\0' or struct.unpack_from('<H',b,pe+4)[0]!=0x8664 or struct.unpack_from('<H',b,opt)[0]!=0x20b:return None
        n=struct.unpack_from('<H',b,pe+6)[0];osz=struct.unpack_from('<H',b,pe+20)[0];table=opt+osz
        if not 1<=n<=32 or osz<240 or table+40*n>len(b):return None
        # Normalize only timestamp, resource directory, security directory, checksum.
        hdr=bytearray(b[pe:table+40*n]);hdr[8:12]=b'\0'*4;hdr[24+64:24+68]=b'\0'*4
        for d in (2,4):hdr[24+112+d*8:24+120+d*8]=b'\0'*8
        h=hashlib.sha256(hdr)
        for i in range(n):
            name,vs,va,size,pos=struct.unpack_from('<8sIIII',b,table+40*i)
            if pos+size>len(b):return None
            if name.rstrip(b'\0')!=b'.rsrc':h.update(b[pos:pos+size])
        return h.hexdigest()
    except (OSError,ValueError,struct.error):return None

# Four known reference images, including the local translation patches.
LAYOUT_PROFILES={'accd63bb5da0185ecdf91dce49fdc2dfd71dd900b84b981934e901642adcb8b6': 'legacy', 'd17a57ec5c76e7ad1bc5d9d736a63cc634050ea7f40f2e0092f0f0c3f5e5cb46': 'legacy', 'a781ba436afafe5283039a4b21c69a06ca1f08cfcce1909202357e2d317605a2': 'patch8', 'e083c293bbd1cf301048e7ff8cfb908286b064ec1e357ce68d3f608ea96d4a87': 'patch8'}
def profile_for_file(path,digest):
    direct=select_profile(digest)
    if direct:return direct
    return LAYOUT_PROFILES.get(code_layout_fingerprint(path))
