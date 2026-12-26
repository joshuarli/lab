##! The xld contract shapes the reduced is_dead reproduction needs (see xld src/contracts/{object,plan}.xsh).

## Where a symbol is defined, as xld contracts.object.Place.
export enum Place { Undefined, Absolute, Common, InSection(Int), InObject(Int, Int), ChunkStart(Str), ChunkEnd(Str), ChunkSize(Str), ImageStart, ImageEnd, TextEnd, DataEnd, BssStart }

## One input section, as xld contracts.object.Section.
export type Section = {name: Str, kind: Int, flags: Int, align: Int, entry_size: Int, size: Int, link: Int, info: Int, data: Bytes}

## One symbol, as xld contracts.object.Symbol.
export type Symbol = {name: Str, value: Int, size: Int, bind: Int, kind: Int, visibility: Int, place: Place, suffix: Str = ""}

## One relocatable object, as xld contracts.object.Object (relocations elided).
export type Object = {name: Str, sections: List[Section], symbols: List[Symbol], first_global: Int, relocations: List[List[Int]]}

## A symbol definition site, as xld contracts.plan.Site.
export type Site = {object: Int, symbol: Int}

## The resolved link, as xld contracts.plan.Resolution (slots elided).
export type Resolution = {objects: List[Object], sites: Map[Site]}

## Addresses and file positions per object section, as xld contracts.plan.Layout.
export type Layout = {addresses: List[List[Int?]], positions: List[List[Int?]], file_size: Int}
