"""V21 design sheets. Mesh distances are metres in the original rig rest space."""
VERSION = '0.21.0'
BASE_COMMIT = '59af33c8b5c1ca8f4893b1c9f010dd3244739f66'
LOCK = {
    'harbor-courier-review': (
        '93b3e5dd0dba63975858f67d4da4ad48ce8595cc45ac7e344051af9abb11dfae',
        '689bfd4a8d9de41ec8a4ed5069f8bce569b5c77ef275e986e16a215784a2a143',
        'd7116049f7d2518e0e67d2457b88273654d0066357ed50b897caf531ebfeacd7'),
    'taiwan-oldman-review': (
        'fc4db3aee075b31de667b608e2ffc346fdc83d6299dbe6cd7d9ec57d12632def',
        '8b9a2c5a28fdc363b39068a47f34cdb0823b97d6ef81b95066405a7b57134c43',
        '4fed5adcf4890f482b38b932181569cb0f003e81a700b207390e646457f327b5')
}


def design(key, name, trade, note, colors, silhouette, face, hair, frames=None):
    return dict(id='port-'+key, key=key, name=name, trade=trade, note=note,
                base=list(LOCK)[int(key in ('song', 'hai', 'wen'))],
                palette=dict(zip(('shell','inlay','trousers','thread','hair','strand','skin','lip'),
                                 colors.split(),strict=True)),
                silhouette=dict(zip(('shoulder','rib','waist','hip','leg'),silhouette,strict=True)),
                face=dict(zip(('jaw','cheek','bridge_mm','chin_mm','brow_mm','mouth_mm'),face,strict=True)),
                hair=hair, frames=frames)


CAST = [
    design('qing','以晴','陶藝師','圓下顎與高髮髻，陶紅立領短外套配深靛長褲',
           'ad4a36 edc7a3 32425a f3bd73 33212a 61373a cd8b69 994c47',
           (.96,.96,1.12,.93,.91),(.12,.06,-3,2,2,1.8),'bun'),
    design('wen','文修','書店主人','長臉、細框鏡與灰白短髮，靛藍襯衣配砂岩色長褲',
           '2e597c d3d2bc 897059 d8ac69 534f49 998675 c68c6d 96524a',
           (.98,.95,.97,.94,.94),(-.09,-.025,3.2,-3,2,.5),'silver','round'),
    design('lan','沐嵐','潮間帶調查員','短髮與收窄下巴，海藍雙排扣工作服配直筒褲',
           '146466 8ec2af 485458 f2bd60 161c28 323349 e2ac8b ab5c56',
           (1.04,1.01,1.07,.88,.88),(-.08,.025,1.7,-3,0,.6),'bob','oval'),
    design('hai','海叔','船舶木工','寬顎、短鬍與針織帽，寬肩厚腰，赭黃色工作衫',
           'b5652e 623826 384550 f8d69f 4b3933 896855 b57755 8d5044',
           (1.07,1.09,1.15,1.02,1.03),(.14,.085,2,1,-1,1.7),'watchcap'),
    design('rui','芮安','單車領騎員','高顴骨與束髮辮，葡萄紫拉鍊運動衫配深色窄褲',
           '653b62 e6a193 303549 ead6bf 592b20 985033 ab684c 823d39',
           (.98,.93,1.04,.85,.83),(.025,.085,-1,4,-2,2.6),'braid'),
    design('song','松伯','茶園主人','方正下顎、八字鬍與編織寬簷帽，橄欖綠上衣',
           '4d6847 d2ad6d 60564a e3c082 655448 ac9478 d29069 945146',
           (1.02,1.01,1.035,.975,.96),(.065,-.04,-2.7,-2.5,.4,-.8),'straw')
]
