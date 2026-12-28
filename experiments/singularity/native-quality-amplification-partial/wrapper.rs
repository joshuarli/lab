// Semantic-only wrapper, not a timing driver.
fn variant_data(j: i64) -> Vec<u8> {
    (0..65536).map(|i| ((31*i+7+j)%251) as u8).collect()
}

fn variant(kernel: &str, j: i64) -> i64 {
    match kernel {
        "search" => {
            let starts: Vec<i64> = (0..256).map(|i| i*(12+j%4)+j/4).collect();
            search(&starts,1024)
        }
        "adler" => adler_loop(&variant_data(j),1),
        "wordmix" => wordmix(2685821657736338717+j,1024),
        "listsum" => {
            let values: Vec<i64>=(0..256).map(|i|16*i+j).collect();
            listsum(&values,1)
        }
        "elfread" => elfread(&variant_data(j),1024),
        "merge" => {
            let a: Vec<i64>=(0..256).map(|i|16*i+j).collect();
            let b: Vec<i64>=(0..256).map(|i|16*i+j+j%8).collect();
            merge(&a,&b,1)
        }
        _ => unreachable!("validated kernel"),
    }
}

fn fold_variants(kernel: &str, count: i64, start: i64, step: i64) -> i64 {
    let mut index=start;
    let mut k=0;
    let mut acc=0;
    while k<count {
        let mut residue=variant(kernel,index)%1000003;
        if residue<0 { residue+=1000003; }
        acc=(acc*257+residue)%1000003;
        index=(index+step)%64;
        k+=1;
    }
    acc
}

fn main() {
    let args: Vec<String>=env::args().collect();
    let mode=&args[1];
    if mode=="bounds" {
        let data=vec![0,1,2,3,4,5,6,128];
        let starts:Vec<i64>=(0..256).map(|i|i*12).collect();
        println!("u64_at_0\t{}",u64_at(&data,0));
        println!("u64_at_1\t{}",u64_at(&data,1));
        println!("locate_negative\t{}",locate(&starts,4096,-1));
        println!("locate_upper\t{}",locate(&starts,4096,4096));
        println!("merge_duplicate\t{}",variant("merge",0));
        println!("wordmix_zero_count\t{}",wordmix(2685821657736338717,0));
        println!("search_zero_count\t{}",search(&starts,0));
        println!("adler_zero_count\t{}",adler_loop(&data,0));
        println!("listsum_zero_count\t{}",listsum(&starts,0));
        println!("elfread_zero_count\t{}",elfread(&data,0));
        println!("merge_zero_count\t{}",merge(&starts,&starts,0));
        return;
    }
    let kernel=&args[2];
    if !["search","adler","wordmix","listsum","elfread","merge"].contains(&kernel.as_str()) {
        eprintln!("unknown kernel");
        std::process::exit(3);
    }
    if mode=="units" {
        for j in 0..64 { println!("{}\t{}",j,variant(kernel,j)); }
        return;
    }
    if mode=="fold" {
        let count:i64=args[3].parse().unwrap();
        let start:i64=args[4].parse().unwrap();
        let step:i64=args[5].parse().unwrap();
        if count<1 || count>65 || start<0 || start>=64 || step<1 || step>=64 || step%2!=1 {
            eprintln!("invalid semantic schedule");
            std::process::exit(3);
        }
        println!("{}\t{}",count,fold_variants(kernel,count,start,step));
        return;
    }
    eprintln!("unknown mode");
    std::process::exit(3);
}
