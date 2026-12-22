# model, face+hands, materials, clothing, rig+skin, animation, skill animation, skill effects, readability
C=['Model','Face, hands','Materials','Clothing','Rig, skin','Animation','Skill anim','Skill effects','Readability']
S={'Narda':[6,5,5,3,4,4,4,4,6],'Jumong':[6,5,5,5,4,4,6,7,5],'Inggo':[7,5,4,6,5,4,6,5,5],'Jopay':[6,6,5,5,4,4,5,3,6],'Oriang':[6,5,5,4,3,4,4,5,5],'Paeng':[6,7,6,5,3,4,6,7,5],
'Kikay':[6,6,6,4,4,4,4,4,3],'Karding':[7,7,7,5,5,4,7,7,4],'Manoy':[6,6,6,4,4,4,6,6,5],'Tere':[5,5,5,4,5,4,5,5,6],'Pamela':[7,7,6,5,5,4,6,6,4],'Domeng':[7,6,5,4,3,4,6,4,7]}
if __name__=='__main__':
    print('| Hero | '+' | '.join(C)+' | Average |\n|'+'---|'*11)
    for h,v in S.items():print(f'| {h} | '+' | '.join(map(str,v))+f' | {sum(v)/9:.1f} |')
    print('| **Average** | '+' | '.join(f'{sum(v[i] for v in S.values())/12:.1f}' for i in range(9))+f' | {sum(map(sum,S.values()))/108:.1f} |')
