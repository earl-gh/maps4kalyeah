# second half of the build: colours, bumps, data, page
cd __WORK__/n43; bash go3.sh && bash ../inst.sh; cd ../nrd; python3 page.py; cp narda.js narda.json core.js site/; echo BUILT
